#!/bin/sh
# Vault初始化脚本 / Vault Initialization Script
# 配置密钥引擎和策略 / Configure secret engines and policies

set -e

echo "等待Vault就绪... / Waiting for Vault to be ready..."
sleep 5

echo "配置KV密钥引擎... / Configuring KV secret engine..."
# 启用KV v2密钥引擎 / Enable KV v2 secret engine
vault secrets enable -path=secret -version=2 kv 2>/dev/null || echo "KV engine already enabled"

echo "创建平台密钥路径... / Creating platform secret paths..."
# 创建平台级密钥 / Create platform-level secrets
vault kv put secret/platform/database \
    host="postgres" \
    port="5432" \
    username="quant_user" \
    password="change_me_in_production"

vault kv put secret/platform/redis \
    host="redis" \
    port="6379" \
    password=""

vault kv put secret/platform/mlflow \
    tracking_uri="http://mlflow:5000" \
    artifact_root="/mlflow/artifacts"

echo "创建策略... / Creating policies..."
# 创建管理员策略 / Create admin policy
vault policy write admin - <<EOF
path "secret/*" {
  capabilities = ["create", "read", "update", "delete", "list"]
}
path "auth/*" {
  capabilities = ["create", "read", "update", "delete", "list"]
}
EOF

# 创建运维策略 / Create operator policy
vault policy write operator - <<EOF
path "secret/data/platform/*" {
  capabilities = ["read", "list"]
}
path "secret/metadata/platform/*" {
  capabilities = ["read", "list"]
}
EOF

# 创建用户策略 / Create user policy
vault policy write user - <<EOF
path "secret/data/users/{{identity.entity.name}}/*" {
  capabilities = ["create", "read", "update", "delete", "list"]
}
path "secret/metadata/users/{{identity.entity.name}}/*" {
  capabilities = ["read", "list"]
}
EOF

# 创建只读策略 / Create readonly policy
vault policy write readonly - <<EOF
path "secret/data/*" {
  capabilities = ["read", "list"]
}
path "secret/metadata/*" {
  capabilities = ["read", "list"]
}
EOF

echo "启用审计日志... / Enabling audit logging..."
vault audit enable file file_path=/vault/logs/audit.log 2>/dev/null || echo "Audit already enabled"

echo "Vault初始化完成! / Vault initialization completed!"
echo "Root Token: dev-root-token"
echo "Vault UI: http://localhost:8200/ui"
