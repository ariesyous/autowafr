import json
import re

# Load existing data
with open('data/waf_question_bank.json', 'r') as f:
    data = json.load(f)

# Define the new content structure based on user input
new_content = {
    "OPS": [
        {
            "id": "OPS01",
            "question": "How do you determine what your priorities are?",
            "best_practices": [
                "Evaluate external customer needs",
                "Evaluate internal customer needs",
                "Evaluate governance requirements",
                "Evaluate compliance requirements",
                "Evaluate threat landscape",
                "Evaluate tradeoffs while managing benefits and risks"
            ]
        },
        {
            "id": "OPS02",
            "question": "How do you structure your organization to support your business outcomes?",
            "best_practices": [
                "Resources have identified owners",
                "Processes and procedures have identified owners",
                "Operations activities have identified owners responsible for their performance",
                "Mechanisms exist to manage responsibilities and ownership",
                "Mechanisms exist to request additions, changes, and exceptions",
                "Responsibilities between teams are predefined or negotiated"
            ]
        },
        {
            "id": "OPS03",
            "question": "How does your organizational culture support your business outcomes?",
            "best_practices": [
                "Provide executive sponsorship",
                "Team members are empowered to take action when outcomes are at risk",
                "Escalation is encouraged",
                "Communications are timely, clear, and actionable",
                "Experimentation is encouraged",
                "Team members are encouraged to maintain and grow their skill sets",
                "Resource teams appropriately"
            ]
        },
        {
            "id": "OPS04",
            "question": "How do you implement observability in your workload?",
            "best_practices": [
                "Identify key performance indicators",
                "Implement application telemetry",
                "Implement user experience telemetry",
                "Implement dependency telemetry",
                "Implement distributed tracing"
            ]
        },
        {
            "id": "OPS05",
            "question": "How do you reduce defects, ease remediation, and improve flow into production?",
            "best_practices": [
                "Use version control",
                "Test and validate changes",
                "Use configuration management systems",
                "Use build and deployment management systems",
                "Perform patch management",
                "Share design standards",
                "Implement practices to improve code quality",
                "Use multiple environments",
                "Make frequent, small, reversible changes",
                "Fully automate integration and deployment"
            ]
        },
        {
            "id": "OPS06",
            "question": "How do you mitigate deployment risks?",
            "best_practices": [
                "Plan for unsuccessful changes",
                "Test deployments",
                "Employ safe deployment strategies",
                "Automate testing and rollback"
            ]
        },
        {
            "id": "OPS07",
            "question": "How do you know that you are ready to support a workload?",
            "best_practices": [
                "Ensure personnel capability",
                "Ensure a consistent review of operational readiness",
                "Use runbooks to perform procedures",
                "Use playbooks to investigate issues",
                "Make informed decisions to deploy systems and changes",
                "Create support plans for production workloads"
            ]
        },
        {
            "id": "OPS08",
            "question": "How do you utilize workload observability in your organization?",
            "best_practices": [
                "Analyze workload metrics",
                "Analyze workload logs",
                "Analyze workload traces",
                "Create actionable alerts",
                "Create dashboards"
            ]
        },
        {
            "id": "OPS09",
            "question": "How do you understand the health of your operations?",
            "best_practices": [
                "Measure operations goals and KPIs with metrics",
                "Communicate status and trends to ensure visibility into operation",
                "Review operations metrics and prioritize improvement"
            ]
        },
        {
            "id": "OPS10",
            "question": "How do you manage workload and operations events?",
            "best_practices": [
                "Use a process for event, incident, and problem management",
                "Have a process per alert",
                "Prioritize operational events based on business impact",
                "Define escalation paths",
                "Define a customer communication plan for service-impacting events",
                "Communicate status through dashboards",
                "Automate responses to events"
            ]
        },
        {
            "id": "OPS11",
            "question": "How do you evolve operations?",
            "best_practices": [
                "Have a process for continuous improvement",
                "Perform post-incident analysis",
                "Implement feedback loops",
                "Perform knowledge management",
                "Define drivers for improvement",
                "Validate insights",
                "Perform operations metrics reviews",
                "Document and share lessons learned",
                "Allocate time to make improvements"
            ]
        }
    ],
    "SEC": [
        {
            "id": "SEC01",
            "question": "How do you securely operate your workload?",
            "best_practices": [
                "Separate workloads using accounts",
                "Secure account root user and properties",
                "Identify and validate control objectives",
                "Stay up to date with security threats and recommendations",
                "Reduce security management scope",
                "Automate deployment of standard security controls",
                "Identify threats and prioritize mitigations using a threat model",
                "Evaluate and implement new security services and features regularly"
            ]
        },
        {
            "id": "SEC02",
            "question": "How do you manage authentication for people and machines?",
            "best_practices": [
                "Use strong sign-in mechanisms",
                "Use temporary credentials",
                "Store and use secrets securely",
                "Rely on a centralized identity provider",
                "Audit and rotate credentials periodically",
                "Employ user groups and attributes"
            ]
        },
        {
            "id": "SEC03",
            "question": "How do you manage permissions for people and machines?",
            "best_practices": [
                "Define access requirements",
                "Grant least privilege access",
                "Establish emergency access process",
                "Reduce permissions continuously",
                "Define permission guardrails for your organization",
                "Manage access based on lifecycle",
                "Analyze public and cross-account access",
                "Share resources securely within your organization",
                "Share resources securely with a third party"
            ]
        },
        {
            "id": "SEC04",
            "question": "How do you detect and investigate security events?",
            "best_practices": [
                "Configure service and application logging",
                "Capture logs, findings, and metrics in standardized locations",
                "Correlate and enrich security alerts",
                "Initiate remediation for non-compliant resources"
            ]
        },
        {
            "id": "SEC05",
            "question": "How do you protect your network resources?",
            "best_practices": [
                "Create network layers",
                "Control traffic flow within your network layers",
                "Implement inspection-based protection",
                "Automate network protection"
            ]
        },
        {
            "id": "SEC06",
            "question": "How do you protect your compute resources?",
            "best_practices": [
                "Perform vulnerability management",
                "Provision compute from hardened images",
                "Reduce manual management and interactive access",
                "Validate software integrity",
                "Automate compute protection"
            ]
        },
        {
            "id": "SEC07",
            "question": "How do you classify your data?",
            "best_practices": [
                "Understand your data classification scheme",
                "Apply data protection controls based on data sensitivity",
                "Automate identification and classification",
                "Define scalable data lifecycle management"
            ]
        },
        {
            "id": "SEC08",
            "question": "How do you protect your data at rest?",
            "best_practices": [
                "Implement secure key management",
                "Enforce encryption at rest",
                "Automate data at rest protection",
                "Enforce access control"
            ]
        },
        {
            "id": "SEC09",
            "question": "How do you protect your data in transit?",
            "best_practices": [
                "Implement secure key and certificate management",
                "Enforce encryption in transit",
                "Authenticate network communications"
            ]
        },
        {
            "id": "SEC10",
            "question": "How do you anticipate, respond to, and recover from incidents?",
            "best_practices": [
                "Identify key personnel and external resources",
                "Develop incident management plans",
                "Prepare forensic capabilities",
                "Develop and test security incident response playbooks",
                "Pre-provision access",
                "Pre-deploy tools",
                "Run simulations",
                "Establish a framework for learning from incidents"
            ]
        },
        {
            "id": "SEC11",
            "question": "How do you incorporate and validate the security properties of applications throughout the design, development, and deployment lifecycle?",
            "best_practices": [
                "Train for application security",
                "Automate testing throughout the development and release lifecycle",
                "Perform regular penetration testing",
                "Conduct code reviews",
                "Centralize services for packages and dependencies",
                "Deploy software programmatically",
                "Regularly assess security properties of the pipelines",
                "Build a program that embeds security ownership in workload teams"
            ]
        }
    ],
    "REL": [
        {
            "id": "REL01",
            "question": "How do you manage Service Quotas and constraints?",
            "best_practices": [
                "Aware of service quotas and constraints",
                "Manage service quotas across accounts and regions",
                "Accommodate fixed service quotas and constraints through architecture",
                "Monitor and manage quotas",
                "Automate quota management",
                "Ensure that a sufficient gap exists between current quotas and maximum usage to accommodate failover"
            ]
        },
        {
            "id": "REL02",
            "question": "How do you plan your network topology?",
            "best_practices": [
                "Use highly available network connectivity for public endpoints",
                "Provision redundant connectivity between private networks",
                "Ensure IP subnet allocation accounts for expansion",
                "Prefer hub-and-spoke topologies",
                "Enforce non-overlapping private IP ranges"
            ]
        },
        {
            "id": "REL03",
            "question": "How do you design your workload service architecture?",
            "best_practices": [
                "Choose how to segment your workload",
                "Build services focused on specific business domains",
                "Provide service contracts per API"
            ]
        },
        {
            "id": "REL04",
            "question": "How do you design interactions in a distributed system to prevent failures?",
            "best_practices": [
                "Identify the kind of distributed systems you depend on",
                "Implement loosely coupled dependencies",
                "Do constant work",
                "Make mutating operations idempotent"
            ]
        },
        {
            "id": "REL05",
            "question": "How do you design interactions in a distributed system to mitigate or withstand failures?",
            "best_practices": [
                "Implement graceful degradation",
                "Throttle requests",
                "Control and limit retry calls",
                "Fail fast and limit queues",
                "Set client timeouts",
                "Make systems stateless where possible",
                "Implement emergency levers"
            ]
        },
        {
            "id": "REL06",
            "question": "How do you monitor workload resources?",
            "best_practices": [
                "Monitor all components (Generation)",
                "Define and calculate metrics (Aggregation)",
                "Send notifications (Real-time processing)",
                "Automate responses",
                "Analyze logs",
                "Regularly review monitoring and alerting",
                "Monitor end-to-end tracing"
            ]
        },
        {
            "id": "REL07",
            "question": "How do you design your workload to adapt to changes in demand?",
            "best_practices": [
                "Use automation when scaling resources",
                "Obtain resources upon detection of impairment",
                "Obtain resources when more are needed",
                "Load test your workload"
            ]
        },
        {
            "id": "REL08",
            "question": "How do you implement change?",
            "best_practices": [
                "Use runbooks for standard activities",
                "Integrate functional testing",
                "Integrate resiliency testing",
                "Deploy using immutable infrastructure",
                "Deploy changes with automation"
            ]
        },
        {
            "id": "REL09",
            "question": "How do you back up data?",
            "best_practices": [
                "Identify and back up all data needed",
                "Secure and encrypt backups",
                "Perform data backup automatically",
                "Perform periodic recovery testing"
            ]
        },
        {
            "id": "REL10",
            "question": "How do you use fault isolation to protect your workload?",
            "best_practices": [
                "Deploy the workload to multiple locations",
                "Automate recovery for components constrained to one location",
                "Use bulkhead architectures"
            ]
        },
        {
            "id": "REL11",
            "question": "How do you design your workload to withstand component failures?",
            "best_practices": [
                "Monitor all components to detect failures",
                "Fail over to healthy resources",
                "Automate healing on all layers",
                "Rely on the data plane during recovery",
                "Use static stability to prevent bimodal behavior",
                "Send notifications when events impact availability",
                "Architect to meet availability targets"
            ]
        },
        {
            "id": "REL12",
            "question": "How do you test reliability?",
            "best_practices": [
                "Use playbooks to investigate failures",
                "Perform post-incident analysis",
                "Test scalability and performance",
                "Test resiliency using chaos engineering",
                "Conduct game days regularly"
            ]
        },
        {
            "id": "REL13",
            "question": "How do you plan for disaster recovery (DR)?",
            "best_practices": [
                "Define recovery objectives (RTO/RPO)",
                "Use defined recovery strategies",
                "Test DR implementation",
                "Manage configuration drift at the DR site",
                "Automate recovery"
            ]
        }
    ],
    "PERF": [
        {
            "id": "PERF01",
            "question": "How do you select appropriate cloud resources and architecture for your workload?",
            "best_practices": [
                "Learn about available cloud services",
                "Use guidance from cloud provider/partners",
                "Factor cost into decisions",
                "Evaluate how trade-offs impact customers",
                "Use policies and reference architectures",
                "Use benchmarking",
                "Use a data-driven approach"
            ]
        },
        {
            "id": "PERF02",
            "question": "How do you select and use compute resources in your workload?",
            "best_practices": [
                "Select the best compute options",
                "Understand available configuration features",
                "Collect compute-related metrics",
                "Configure and right-size resources",
                "Scale compute resources dynamically",
                "Use hardware-based accelerators"
            ]
        },
        {
            "id": "PERF03",
            "question": "How do you store, manage, and access data in your workload?",
            "best_practices": [
                "Use a purpose-built data store",
                "Evaluate available configuration options",
                "Collect and record data store metrics",
                "Implement strategies to improve query performance",
                "Implement data access patterns that utilize caching"
            ]
        },
        {
            "id": "PERF04",
            "question": "How do you select and configure networking resources in your workload?",
            "best_practices": [
                "Understand how networking impacts performance",
                "Evaluate available networking features",
                "Choose appropriate connectivity (Direct Connect/VPN)",
                "Use load balancing",
                "Choose network protocols to improve performance",
                "Choose workload location based on requirements",
                "Optimize network configuration based on metrics"
            ]
        },
        {
            "id": "PERF05",
            "question": "How do your organizational practices and culture contribute to performance efficiency in the cloud?",
            "best_practices": [
                "Establish KPIs to measure health",
                "Use monitoring solutions for critical areas",
                "Define a process to improve performance",
                "Load test your workload",
                "Use automation to proactively remediate",
                "Keep workload/services up-to-date",
                "Review metrics at regular intervals"
            ]
        }
    ],
    "COST": [
        {
            "id": "COST01",
            "question": "How do you implement cloud financial management?",
            "best_practices": [
                "Establish ownership of cost optimization",
                "Establish a partnership between finance and technology",
                "Establish cloud budgets and forecasts",
                "Implement cost awareness in organizational processes",
                "Report and notify on cost optimization",
                "Monitor cost proactively",
                "Keep up-to-date with new service releases",
                "Create a cost-aware culture",
                "Quantify business value from cost optimization"
            ]
        },
        {
            "id": "COST02",
            "question": "How do you govern usage?",
            "best_practices": [
                "Develop policies based on requirements",
                "Implement goals and targets",
                "Implement an account structure",
                "Implement groups and roles",
                "Implement cost controls",
                "Track project lifecycle"
            ]
        },
        {
            "id": "COST03",
            "question": "How do you monitor your cost and usage?",
            "best_practices": [
                "Configure detailed information sources",
                "Add organization information to cost/usage",
                "Identify cost attribution categories",
                "Establish organization metrics",
                "Configure billing and cost management tools",
                "Allocate costs based on workload metrics"
            ]
        },
        {
            "id": "COST04",
            "question": "How do you decommission resources?",
            "best_practices": [
                "Track resources over their lifetime",
                "Implement a decommissioning process",
                "Decommission resources (Audit/Audit events)",
                "Decommission resources automatically",
                "Enforce data retention policies"
            ]
        },
        {
            "id": "COST05",
            "question": "How do you evaluate cost when you select services?",
            "best_practices": [
                "Identify organization requirements for cost",
                "Analyze all components of the workload",
                "Perform a thorough analysis of each component",
                "Select software with cost-effective licensing",
                "Use application-level and managed services",
                "Perform cost analysis for different usage over time"
            ]
        },
        {
            "id": "COST06",
            "question": "How do you meet cost targets when you select resource type, size and number?",
            "best_practices": [
                "Perform cost modeling",
                "Select resource type/size/number based on data",
                "Select automatically based on metrics",
                "Consider using shared resources"
            ]
        },
        {
            "id": "COST07",
            "question": "How do you use pricing models to reduce cost?",
            "best_practices": [
                "Perform pricing model analysis",
                "Choose Regions based on cost",
                "Select third-party agreements with cost-efficient terms",
                "Implement pricing models for all components",
                "Perform analysis at the management account level"
            ]
        },
        {
            "id": "COST08",
            "question": "How do you plan for data transfer charges?",
            "best_practices": [
                "Perform data transfer modeling",
                "Select components to optimize data transfer cost",
                "Implement services to reduce data transfer costs"
            ]
        },
        {
            "id": "COST09",
            "question": "How do you manage demand, and supply resources?",
            "best_practices": [
                "Perform workload demand analysis",
                "Implement a buffer or throttle to manage demand",
                "Supply resources dynamically"
            ]
        },
        {
            "id": "COST10",
            "question": "How do you evaluate new services?",
            "best_practices": [
                "Develop a workload review process",
                "Review and analyze this workload regularly"
            ]
        },
        {
            "id": "COST11",
            "question": "How do you evaluate the cost of effort?",
            "best_practices": [
                "Perform automation for operations"
            ]
        }
    ],
    "SUS": [
        {
            "id": "SUS01",
            "question": "How do you select Regions for your workload?",
            "best_practices": [
                "Choose Region based on both business requirements and sustainability goals"
            ]
        },
        {
            "id": "SUS02",
            "question": "How do you align cloud resources to your demand?",
            "best_practices": [
                "Scale infrastructure with user load",
                "Align SLAs with sustainability goals",
                "Decrease creation and maintenance of unused assets",
                "Optimize geographic placement based on networking requirements",
                "Optimize team member resources for activities performed",
                "Implement buffering or throttling to flatten the demand curve"
            ]
        },
        {
            "id": "SUS03",
            "question": "How do you take advantage of software and architecture patterns to support your sustainability goals?",
            "best_practices": [
                "Optimize software/architecture for asynchronous and scheduled jobs",
                "Remove or refactor workload components with low or no use",
                "Optimize areas of code that consume most time/resources",
                "Optimize impact on devices and equipment",
                "Use patterns and architectures that best support data access and storage patterns"
            ]
        },
        {
            "id": "SUS04",
            "question": "How do you take advantage of data management policies and patterns to support your sustainability goals?",
            "best_practices": [
                "Implement a data classification policy",
                "Use technologies that support data access and storage patterns",
                "Use policies to manage the lifecycle of your datasets",
                "Use elasticity and automation to expand block storage or file system",
                "Remove unneeded or redundant data",
                "Use shared file systems or storage to access common data",
                "Minimize data movement across networks",
                "Back up data only when difficult to recreate"
            ]
        },
        {
            "id": "SUS05",
            "question": "How do you select and use cloud hardware and services in your architecture to support your sustainability goals?",
            "best_practices": [
                "Use the minimum amount of hardware to meet your needs",
                "Use instance types with the least impact",
                "Use managed services",
                "Optimize your use of hardware-based compute accelerators"
            ]
        },
        {
            "id": "SUS06",
            "question": "How do your organizational processes support your sustainability goals?",
            "best_practices": [
                "Communicate and cascade your sustainability goals",
                "Evaluate and test software and architecture for sustainability improvements",
                "Keep your workload up-to-date",
                "Increase utilization of build environments",
                "Use managed device farms for testing"
            ]
        }
    ]
}

# Update the pillars
for pillar in data['pillars']:
    pillar_code = pillar['code']
    if pillar_code in new_content:
        # Create a map of existing questions for this pillar to preserve keywords
        existing_questions_map = {q['id']: q for q in pillar['questions']}
        
        updated_questions = []
        for new_q in new_content[pillar_code]:
            q_id = new_q['id']
            # Start with the new question data
            merged_q = new_q.copy()
            
            # If exisiting question exists, copy keywords
            if q_id in existing_questions_map:
                merged_q['keywords'] = existing_questions_map[q_id].get('keywords', [])
            
            # Special handling for PERF remapping (approximate) to preserve some keywords
            elif pillar_code == "PERF":
                 # Old PERF05 (Networking) -> New PERF04
                 if q_id == "PERF04" and "PERF05" in existing_questions_map:
                     merged_q['keywords'] = existing_questions_map["PERF05"].get('keywords', [])
                 # Old PERF03 (Storage) -> New PERF03 (Data) - roughly similar
                 elif q_id == "PERF03" and "PERF03" in existing_questions_map:
                     merged_q['keywords'] = existing_questions_map["PERF03"].get('keywords', [])
                 else:
                     merged_q['keywords'] = [] # New or no clear map
            else:
                merged_q['keywords'] = [] # New question
            
            updated_questions.append(merged_q)
        
        pillar['questions'] = updated_questions

# Write back the updated json
with open('data/waf_question_bank.json', 'w') as f:
    json.dump(data, f, indent=2)

print("Successfully updated waf_question_bank.json")
