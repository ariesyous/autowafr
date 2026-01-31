-- Migration: Add AWS Well-Architected Tool workloads table
-- Date: 2026-01-31

CREATE TABLE IF NOT EXISTS wat_workloads (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    analysis_result_id INTEGER REFERENCES analysis_results(id) ON DELETE SET NULL,
    workload_id VARCHAR(64) NOT NULL,
    workload_arn TEXT NOT NULL,
    workload_name VARCHAR(255) NOT NULL,
    aws_region VARCHAR(50) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    last_pushed_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX IF NOT EXISTS idx_wat_workloads_user ON wat_workloads(user_id);
CREATE INDEX IF NOT EXISTS idx_wat_workloads_workload_id ON wat_workloads(workload_id);
