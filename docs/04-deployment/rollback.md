# 🔄 DIRECTUS FLOWS ROLLBACK PROCEDURES

## Emergency Rollback Commands

### Level 1: Disable Individual Flow
```bash
# Access Directus admin panel
# Navigate to Settings > Flows
# Find problematic flow and set status to "Inactive"
```

### Level 2: Restore Schema Snapshot
```bash
# Restore Directus schema from backup
docker exec auriel-directus npx directus schema apply /directus/backup_pre_flows_20250726_042538.yaml

# Restart Directus service
docker restart auriel-directus
```

### Level 3: Complete Database Restore
```bash
# Stop all services
docker-compose down

# Restore database from backup
docker exec auriel-postgres psql -U ${MINIO_ROOT_USER} -d auriel_ai_db < backup_database_pre_flows_20250726_042538.sql

# Restart all services
docker-compose up -d
```

## Pre-Rollback Checklist
- [ ] Identify root cause of issue
- [ ] Document current system state
- [ ] Notify team of rollback operation
- [ ] Verify backup integrity
- [ ] Plan post-rollback validation steps

## Post-Rollback Validation
- [ ] Verify all services are running
- [ ] Test core functionality
- [ ] Check data integrity
- [ ] Validate user access
- [ ] Monitor system metrics

## Emergency Contacts
- System Administrator: [Configure as needed]
- Database Administrator: [Configure as needed]
- Development Team Lead: [Configure as needed]

Created: 2025-01-26
Backup Files:
- Schema: backup_pre_flows_20250726_042538.yaml
- Database: backup_database_pre_flows_20250726_042538.sql