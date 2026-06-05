"""
AWS Well-Architected Tool API Client

Provides integration with AWS WAT to:
- Create workloads
- Map autowafr question IDs to WAT question IDs
- Push analysis answers to WAT
"""

import logging
from dataclasses import dataclass, field
from typing import Optional

import boto3
from botocore.exceptions import ClientError

from waf_analyzer import AnalysisResult, AnswerValue

logger = logging.getLogger(__name__)

# Mapping from autowafr pillar codes to AWS WAT pillar IDs
PILLAR_CODE_TO_WAT = {
    "OPS": "operationalExcellence",
    "SEC": "security",
    "REL": "reliability",
    "PERF": "performance",
    "COST": "costOptimization",
    "SUS": "sustainability",
}

# Reverse mapping from WAT pillar IDs to autowafr codes
WAT_TO_PILLAR_CODE = {v: k for k, v in PILLAR_CODE_TO_WAT.items()}

# AWS WAT lens alias for the standard Well-Architected Framework
WAT_LENS_ALIAS = "wellarchitected"


@dataclass
class PushResult:
    """Result of pushing answers to WAT"""
    success_count: int = 0
    failure_count: int = 0
    skipped_count: int = 0
    failures: list[tuple[str, str]] = field(default_factory=list)  # (question_id, error_message)
    workload_url: str = ""


@dataclass
class QuestionMapping:
    """Mapping between autowafr question ID and WAT question details"""
    autowafr_id: str  # e.g., "OPS01"
    wat_question_id: str  # e.g., "ops-01" or internal ID
    wat_pillar_id: str  # e.g., "operationalExcellence"
    question_title: str
    choice_ids: list[str] = field(default_factory=list)  # Available choice IDs
    none_of_these_choice_id: Optional[str] = None  # The "None of these" choice


class WATClient:
    """AWS Well-Architected Tool API client"""

    def __init__(self, region: str = None):
        """
        Initialize WAT client.

        Uses WAT-specific credentials (WAT_AWS_*) if available,
        otherwise falls back to default AWS credentials.

        Args:
            region: AWS region for WAT API calls (defaults to WAT_AWS_REGION or us-east-1)
        """
        import os

        # Use WAT-specific region or provided region or default
        self.region = region or os.environ.get("WAT_AWS_REGION") or os.environ.get("AWS_REGION") or "us-east-1"

        # Check for WAT-specific credentials
        wat_access_key = os.environ.get("WAT_AWS_ACCESS_KEY_ID")
        wat_secret_key = os.environ.get("WAT_AWS_SECRET_ACCESS_KEY")

        if wat_access_key and wat_secret_key:
            # Use WAT-specific credentials
            self.client = boto3.client(
                "wellarchitected",
                region_name=self.region,
                aws_access_key_id=wat_access_key,
                aws_secret_access_key=wat_secret_key,
            )
            logger.info("Using WAT-specific AWS credentials")
        else:
            # Fall back to default credential chain
            self.client = boto3.client("wellarchitected", region_name=self.region)
            logger.info("Using default AWS credentials for WAT")

        self._question_mapping: Optional[dict[str, QuestionMapping]] = None

    def create_workload(
        self,
        name: str,
        description: str,
        environment: str,
        review_owner: str,
        aws_regions: list[str],
        lenses: list[str] = None,
    ) -> tuple[str, str]:
        """
        Create a new WAT workload.

        Args:
            name: Workload name
            description: Workload description
            environment: "PRODUCTION" or "PREPRODUCTION"
            review_owner: Email of review owner
            aws_regions: List of AWS regions (e.g., ["us-east-1"])
            lenses: List of lens aliases (defaults to wellarchitected)

        Returns:
            Tuple of (workload_id, workload_arn)

        Raises:
            ClientError: If workload creation fails
        """
        if lenses is None:
            lenses = [WAT_LENS_ALIAS]

        try:
            response = self.client.create_workload(
                WorkloadName=name,
                Description=description,
                Environment=environment,
                ReviewOwner=review_owner,
                AwsRegions=aws_regions,
                Lenses=lenses,
            )

            workload_id = response["WorkloadId"]
            workload_arn = response.get("WorkloadArn", "")

            logger.info(f"Created WAT workload: {workload_id}")
            return workload_id, workload_arn

        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "Unknown")
            if error_code == "ConflictException":
                raise ValueError(f"Workload with name '{name}' already exists") from e
            raise

    def list_user_workloads(self, max_results: int = 50) -> list[dict]:
        """
        List existing workloads accessible to the user.

        Args:
            max_results: Maximum number of workloads to return

        Returns:
            List of workload summaries with id, name, arn, etc.
        """
        workloads = []
        paginator = self.client.get_paginator("list_workloads")

        try:
            for page in paginator.paginate(MaxResults=min(max_results, 50)):
                for summary in page.get("WorkloadSummaries", []):
                    workloads.append({
                        "workload_id": summary["WorkloadId"],
                        "workload_arn": summary.get("WorkloadArn", ""),
                        "workload_name": summary["WorkloadName"],
                        "owner": summary.get("Owner", ""),
                        "updated_at": summary.get("UpdatedAt"),
                        "lenses": summary.get("Lenses", []),
                    })

                if len(workloads) >= max_results:
                    break

        except ClientError as e:
            logger.error(f"Error listing workloads: {e}")
            raise

        return workloads[:max_results]

    def get_question_mapping(self, workload_id: str) -> dict[str, QuestionMapping]:
        """
        Fetch lens answers and build mapping from autowafr IDs to WAT IDs.

        The mapping is built by:
        1. Fetching all questions from the wellarchitected lens
        2. Grouping by pillar
        3. Mapping autowafr IDs (OPS01, OPS02...) to WAT questions by position

        Args:
            workload_id: WAT workload ID

        Returns:
            Dict mapping autowafr question ID to QuestionMapping
        """
        if self._question_mapping is not None:
            return self._question_mapping

        mapping: dict[str, QuestionMapping] = {}

        # Get questions for each pillar
        for autowafr_code, wat_pillar_id in PILLAR_CODE_TO_WAT.items():
            try:
                pillar_questions = self._get_pillar_questions(workload_id, wat_pillar_id)

                # Map by position: OPS01 = first question, OPS02 = second, etc.
                for idx, q in enumerate(pillar_questions, start=1):
                    autowafr_id = f"{autowafr_code}{idx:02d}"

                    # Find the "None of these" choice
                    none_choice = None
                    for choice in q.get("choices", []):
                        choice_id = choice.get("ChoiceId", "")
                        # None choices typically end with "_no" or contain "none"
                        if choice_id.endswith("_no") or "none" in choice_id.lower():
                            none_choice = choice_id
                            break

                    mapping[autowafr_id] = QuestionMapping(
                        autowafr_id=autowafr_id,
                        wat_question_id=q["question_id"],
                        wat_pillar_id=wat_pillar_id,
                        question_title=q.get("title", ""),
                        choice_ids=[c.get("ChoiceId", "") for c in q.get("choices", [])],
                        none_of_these_choice_id=none_choice,
                    )

            except ClientError as e:
                logger.warning(f"Error fetching questions for pillar {wat_pillar_id}: {e}")
                continue

        self._question_mapping = mapping
        logger.info(f"Built question mapping with {len(mapping)} questions")
        return mapping

    def _get_pillar_questions(self, workload_id: str, pillar_id: str) -> list[dict]:
        """
        Get all questions for a specific pillar.

        Args:
            workload_id: WAT workload ID
            pillar_id: WAT pillar ID (e.g., "operationalExcellence")

        Returns:
            List of question details sorted by question ID
        """
        questions = []
        next_token = None

        while True:
            kwargs = {
                "WorkloadId": workload_id,
                "LensAlias": WAT_LENS_ALIAS,
                "PillarId": pillar_id,
            }
            if next_token:
                kwargs["NextToken"] = next_token

            response = self.client.list_answers(**kwargs)

            for answer in response.get("AnswerSummaries", []):
                # Get full answer details to get choices
                try:
                    full_answer = self.client.get_answer(
                        WorkloadId=workload_id,
                        LensAlias=WAT_LENS_ALIAS,
                        QuestionId=answer["QuestionId"],
                    )
                    answer_data = full_answer.get("Answer", {})
                    questions.append({
                        "question_id": answer["QuestionId"],
                        "title": answer_data.get("QuestionTitle", answer.get("QuestionTitle", "")),
                        "choices": answer_data.get("Choices", []),
                    })
                except ClientError as e:
                    logger.warning(f"Error getting answer details for {answer['QuestionId']}: {e}")
                    questions.append({
                        "question_id": answer["QuestionId"],
                        "title": answer.get("QuestionTitle", ""),
                        "choices": [],
                    })

            next_token = response.get("NextToken")
            if not next_token:
                break

        # Sort by question ID to ensure consistent ordering
        questions.sort(key=lambda q: q["question_id"])
        return questions

    def push_answers(
        self,
        workload_id: str,
        analysis_result: AnalysisResult,
    ) -> PushResult:
        """
        Push all answers from analysis result to WAT.

        Args:
            workload_id: WAT workload ID
            analysis_result: autowafr analysis result

        Returns:
            PushResult with success/failure counts
        """
        result = PushResult()

        # Build question mapping
        mapping = self.get_question_mapping(workload_id)

        if not mapping:
            result.failure_count = 1
            result.failures.append(("", "Failed to build question mapping"))
            return result

        # Process each pillar
        for pillar_analysis in analysis_result.pillar_analyses:
            for answer in pillar_analysis.answers:
                question_id = answer.question_id

                # Check if we have a mapping for this question
                if question_id not in mapping:
                    logger.warning(f"No mapping found for question {question_id}")
                    result.skipped_count += 1
                    continue

                q_mapping = mapping[question_id]

                try:
                    success = self.update_answer(
                        workload_id=workload_id,
                        question_id=q_mapping.wat_question_id,
                        answer_value=answer.answer,
                        best_practices_met=answer.best_practices_met,
                        notes=answer.notes or answer.justification,
                        choice_ids=q_mapping.choice_ids,
                        none_of_these_choice_id=q_mapping.none_of_these_choice_id,
                    )

                    if success:
                        result.success_count += 1
                    else:
                        result.failure_count += 1
                        result.failures.append((question_id, "Update returned False"))

                except ClientError as e:
                    error_msg = str(e)
                    logger.error(f"Error updating answer for {question_id}: {error_msg}")
                    result.failure_count += 1
                    result.failures.append((question_id, error_msg))

        # Generate workload URL
        result.workload_url = self._get_workload_console_url(workload_id)

        return result

    def update_answer(
        self,
        workload_id: str,
        question_id: str,
        answer_value: AnswerValue,
        best_practices_met: list[str],
        notes: str,
        choice_ids: list[str],
        none_of_these_choice_id: Optional[str] = None,
    ) -> bool:
        """
        Update a single question answer in WAT.

        Args:
            workload_id: WAT workload ID
            question_id: WAT question ID
            answer_value: autowafr answer value
            best_practices_met: List of best practices that are met
            notes: Notes to add to the answer
            choice_ids: Available choice IDs for this question
            none_of_these_choice_id: The "None of these" choice ID

        Returns:
            True if successful, False otherwise
        """
        # Determine selected choices based on answer value
        selected_choices = self._map_answer_to_choices(
            answer_value,
            best_practices_met,
            choice_ids,
            none_of_these_choice_id,
        )

        # Determine if applicable
        is_applicable = answer_value != AnswerValue.NOT_APPLICABLE

        try:
            self.client.update_answer(
                WorkloadId=workload_id,
                LensAlias=WAT_LENS_ALIAS,
                QuestionId=question_id,
                SelectedChoices=selected_choices,
                IsApplicable=is_applicable,
                Notes=notes[:2048] if notes else "",  # WAT has a 2048 char limit
            )
            return True

        except ClientError as e:
            logger.error(f"Error updating answer for question {question_id}: {e}")
            raise

    def _map_answer_to_choices(
        self,
        answer_value: AnswerValue,
        best_practices_met: list[str],
        choice_ids: list[str],
        none_of_these_choice_id: Optional[str],
    ) -> list[str]:
        """
        Map autowafr answer value to WAT choice IDs.

        Mapping logic:
        - ALL: Select all best practice choices (exclude "none" choice)
        - MOST/SOME: Select choices matching best_practices_met
        - NONE: Select only the "None of these" choice
        - NOT_APPLICABLE: Empty list (handled by IsApplicable flag)
        - INSUFFICIENT_INFO: Empty list

        Args:
            answer_value: autowafr answer value
            best_practices_met: List of best practices that are met
            choice_ids: Available choice IDs
            none_of_these_choice_id: The "None of these" choice ID

        Returns:
            List of selected choice IDs
        """
        if answer_value == AnswerValue.NOT_APPLICABLE:
            return []

        if answer_value == AnswerValue.INSUFFICIENT_INFO:
            # For insufficient info, we don't select anything
            return []

        if answer_value == AnswerValue.NONE:
            # Select only "None of these"
            if none_of_these_choice_id:
                return [none_of_these_choice_id]
            return []

        if answer_value == AnswerValue.ALL:
            # Select all choices except "None of these"
            return [c for c in choice_ids if c != none_of_these_choice_id]

        # For SOME and MOST, we try to match best practices to choices
        # This is a best-effort match based on text similarity
        selected = []

        if best_practices_met:
            # Try to match each best practice to a choice
            for choice_id in choice_ids:
                if choice_id == none_of_these_choice_id:
                    continue

                # Simple heuristic: check if choice ID parts match best practice keywords
                choice_parts = choice_id.lower().replace("_", " ").replace("-", " ").split()

                for bp in best_practices_met:
                    bp_lower = bp.lower()
                    # Check if significant words from choice appear in best practice
                    matches = sum(1 for part in choice_parts if len(part) > 2 and part in bp_lower)
                    if matches >= 1:
                        selected.append(choice_id)
                        break

        # If we couldn't match any, fall back based on answer value
        if not selected:
            all_choices = [c for c in choice_ids if c != none_of_these_choice_id]
            if answer_value == AnswerValue.MOST and all_choices:
                # Select ~75% of choices for "most"
                count = max(1, int(len(all_choices) * 0.75))
                selected = all_choices[:count]
            elif answer_value == AnswerValue.SOME and all_choices:
                # Select ~25-50% of choices for "some"
                count = max(1, int(len(all_choices) * 0.4))
                selected = all_choices[:count]

        return selected

    def _get_workload_console_url(self, workload_id: str) -> str:
        """
        Generate AWS Console URL for the workload.

        Args:
            workload_id: WAT workload ID

        Returns:
            AWS Console URL for the workload
        """
        return (
            f"https://{self.region}.console.aws.amazon.com/wellarchitected/home"
            f"?region={self.region}#/workload/{workload_id}/dashboard"
        )

    def get_workload(self, workload_id: str) -> Optional[dict]:
        """
        Get workload details.

        Args:
            workload_id: WAT workload ID

        Returns:
            Workload details dict or None if not found
        """
        try:
            response = self.client.get_workload(WorkloadId=workload_id)
            workload = response.get("Workload", {})
            return {
                "workload_id": workload.get("WorkloadId"),
                "workload_arn": workload.get("WorkloadArn"),
                "workload_name": workload.get("WorkloadName"),
                "description": workload.get("Description"),
                "environment": workload.get("Environment"),
                "owner": workload.get("Owner"),
                "review_owner": workload.get("ReviewOwner"),
                "updated_at": workload.get("UpdatedAt"),
            }
        except ClientError as e:
            if e.response.get("Error", {}).get("Code") == "ResourceNotFoundException":
                return None
            raise


def check_aws_credentials() -> tuple[bool, Optional[str]]:
    """
    Check if AWS credentials are configured for WAT.

    Checks WAT-specific credentials first, then falls back to default AWS credentials.

    Returns:
        Tuple of (is_configured, error_message)
    """
    import os

    # Check for WAT-specific credentials first
    has_wat_access_key = bool(os.environ.get("WAT_AWS_ACCESS_KEY_ID"))
    has_wat_secret_key = bool(os.environ.get("WAT_AWS_SECRET_ACCESS_KEY"))

    if has_wat_access_key and has_wat_secret_key:
        return True, None

    # Check for default AWS credentials
    has_access_key = bool(os.environ.get("AWS_ACCESS_KEY_ID"))
    has_secret_key = bool(os.environ.get("AWS_SECRET_ACCESS_KEY"))
    has_profile = bool(os.environ.get("AWS_PROFILE"))

    if has_access_key and has_secret_key:
        return True, None

    if has_profile:
        return True, None

    # Try to use default credential chain
    try:
        session = boto3.Session()
        credentials = session.get_credentials()
        if credentials:
            return True, None
    except Exception:
        pass

    return False, (
        "AWS credentials not configured. "
        "Set WAT_AWS_ACCESS_KEY_ID and WAT_AWS_SECRET_ACCESS_KEY for WAT-specific credentials, "
        "or AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY for shared credentials."
    )


def check_wat_permissions(region: str = None) -> tuple[bool, Optional[str]]:
    """
    Check if the current credentials have WAT permissions.

    Uses WAT-specific credentials if available.

    Args:
        region: AWS region (defaults to WAT_AWS_REGION or us-east-1)

    Returns:
        Tuple of (has_permissions, error_message)
    """
    import os

    # Determine region
    check_region = region or os.environ.get("WAT_AWS_REGION") or os.environ.get("AWS_REGION") or "us-east-1"

    # Check for WAT-specific credentials
    wat_access_key = os.environ.get("WAT_AWS_ACCESS_KEY_ID")
    wat_secret_key = os.environ.get("WAT_AWS_SECRET_ACCESS_KEY")

    try:
        if wat_access_key and wat_secret_key:
            client = boto3.client(
                "wellarchitected",
                region_name=check_region,
                aws_access_key_id=wat_access_key,
                aws_secret_access_key=wat_secret_key,
            )
        else:
            client = boto3.client("wellarchitected", region_name=check_region)

        # Try to list workloads (requires minimal permissions)
        client.list_workloads(MaxResults=1)
        return True, None

    except ClientError as e:
        error_code = e.response.get("Error", {}).get("Code", "Unknown")
        if error_code in ("AccessDeniedException", "UnauthorizedAccess"):
            return False, (
                "Insufficient IAM permissions for Well-Architected Tool. "
                "Required permissions: wellarchitected:CreateWorkload, "
                "wellarchitected:ListWorkloads, wellarchitected:UpdateAnswer, "
                "wellarchitected:ListAnswers, wellarchitected:GetAnswer"
            )
        return False, f"Error checking permissions: {e}"

    except Exception as e:
        return False, f"Error connecting to AWS: {e}"
