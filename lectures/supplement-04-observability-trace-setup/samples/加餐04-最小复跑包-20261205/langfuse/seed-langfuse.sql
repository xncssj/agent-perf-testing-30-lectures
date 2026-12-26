-- Langfuse 4.45.1 无人值守开通种子（最小复跑包模板）。
--
-- 背景：v4 首次启动的 INIT 变量在某些组合下会静默不播种（4.45.1 还需同时
-- 设置 LANGFUSE_INIT_ORG_ID）；本模板绕过 INIT，直接以单事务播六表。
--
-- 用法（在 langfuse compose 目录，先把 .env 里的三项填好）：
--   docker compose --env-file .env -f docker-compose.yml \
--     -f <本包>/compose/compose.langfuse.override.yml \
--     exec -T postgres psql -U postgres -d postgres -v ON_ERROR_STOP=1 \
--     -v public_key="$LANGFUSE_INIT_PROJECT_PUBLIC_KEY" \
--     -v secret_key="$LANGFUSE_INIT_PROJECT_SECRET_KEY" \
--     -v admin_password="$LANGFUSE_INIT_USER_PASSWORD" \
--     -f - < seed-langfuse.sql
--
-- 播种后核对：organizations / users / projects / api_keys 各 1；
-- 用 pk/sk 推一个空事件批次应返回 400（鉴权已通），健康接口返回 4.45.1。
BEGIN;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

INSERT INTO organizations (
  id, name, created_at, updated_at, cloud_config, metadata,
  ai_features_enabled, cloud_billing_cycle_anchor, cloud_billing_cycle_updated_at,
  cloud_current_cycle_usage, cloud_free_tier_usage_threshold_state,
  ai_telemetry_enabled, sfdc_org_id, feature_flag_org_defaults
) VALUES (
  '3ba7ee33-9ee8-4625-9ab7-d2f3aab6bd2b', 'csagent-pt-local',
  now(), now(), NULL, NULL, false, NULL, NULL, NULL, NULL, false, NULL, DEFAULT
);

INSERT INTO users (
  id, name, email, email_verified, password, image, created_at, updated_at,
  feature_flags, admin, v4_beta_enabled, sessions_expired_at
) VALUES (
  'c01c4775-8fcd-429c-990d-24a224cd6d93', 'csadmin',
  'csadmin@csagent-pt.local', now(),
  crypt(:'admin_password', gen_salt('bf', 10)),
  NULL, now(), now(), DEFAULT, true, true, NULL
);

INSERT INTO organization_memberships (
  id, org_id, user_id, role, created_at, updated_at
) VALUES (
  '037ccade-3e14-4108-9337-b2c97b1ef3a6',
  '3ba7ee33-9ee8-4625-9ab7-d2f3aab6bd2b',
  'c01c4775-8fcd-429c-990d-24a224cd6d93',
  'OWNER', now(), now()
);

INSERT INTO projects (
  id, created_at, name, updated_at, org_id, deleted_at, retention_days,
  metadata, has_traces, home_dashboard_id
) VALUES (
  '5abf267b-dd7f-4c7a-bf94-15fb4fa6bb5f', now(), 'customer-service-agent',
  now(), '3ba7ee33-9ee8-4625-9ab7-d2f3aab6bd2b', NULL, NULL, NULL, false, NULL
);

INSERT INTO project_memberships (
  project_id, user_id, created_at, updated_at, org_membership_id, role
) VALUES (
  '5abf267b-dd7f-4c7a-bf94-15fb4fa6bb5f',
  'c01c4775-8fcd-429c-990d-24a224cd6d93',
  now(), now(), '037ccade-3e14-4108-9337-b2c97b1ef3a6', 'ADMIN'
);

INSERT INTO api_keys (
  id, created_at, note, public_key, hashed_secret_key, display_secret_key,
  last_used_at, expires_at, project_id, fast_hashed_secret_key,
  organization_id, scope, is_in_app_agent_key, created_by_user_id,
  created_by_api_key_id
) VALUES (
  'fe36f0cc-a715-4abf-853d-45a417468867', now(), NULL,
  :'public_key',
  crypt(:'secret_key', gen_salt('bf', 10)),
  'sk-lf-...',
  NULL, NULL, '5abf267b-dd7f-4c7a-bf94-15fb4fa6bb5f',
  encode(digest(:'secret_key', 'sha256'), 'hex'),
  '3ba7ee33-9ee8-4625-9ab7-d2f3aab6bd2b', 'PROJECT', false,
  'c01c4775-8fcd-429c-990d-24a224cd6d93', NULL
);
COMMIT;
