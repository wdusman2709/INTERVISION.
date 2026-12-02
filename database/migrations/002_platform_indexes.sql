CREATE INDEX IF NOT EXISTS idx_audit_actor_created ON audit_logs(actor_id, created_at);
CREATE INDEX IF NOT EXISTS idx_assessments_owner ON assessments(owner_id, id);
