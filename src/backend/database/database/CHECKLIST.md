# Migration Checklist - Auriel AI MVP

## Pre-Migration
- [ ] Get access to friend's Supabase Pro account
- [ ] Copy new Supabase credentials:
  - [ ] Project URL: _____________________________
  - [ ] Anon Key: _______________________________
  - [ ] Service Role Key: ________________________

## Step 1: Storage Setup
- [ ] Create `videos` bucket (Private)
- [ ] Create `clips` bucket (Public)
- [ ] Create `thumbnails` bucket (Public)
- [ ] Create `training-videos` bucket (Private)
- [ ] Create `temp` bucket (Private)

## Step 2: Database Setup
- [ ] Run `01_create_schema.sql` in SQL Editor
- [ ] Verify all tables created successfully
- [ ] Run `02_rls_policies.sql` in SQL Editor
- [ ] Run `03_storage_policies.sql` in SQL Editor
- [ ] Run `04_ai_schema_updates.sql` in SQL Editor (NEW - for 52 AI modules)
- [ ] Verify new AI tables created (performance_metrics, viral_predictions, etc.)

## Step 3: Configuration Update
- [ ] Run `python migration/update_config.py`
- [ ] Manually verify `.env` files updated:
  - [ ] Root `.env`
  - [ ] `mcp-server/.env`
  - [ ] Any other `.env` files
- [ ] Update MCP server with new tools from `05_mcp_server_updates.js`

## Step 4: Testing
- [ ] Run `python test_simple_connection.py`
- [ ] Connection test passes
- [ ] Run `python test_ai_windows.py`
- [ ] AI integration test passes
- [ ] Run `python add_test_video.py`
- [ ] Test video added successfully

## Step 5: Data Migration (if needed)
- [ ] Export data from old Supabase
- [ ] Import data to new Supabase
- [ ] Verify data integrity

## Post-Migration
- [ ] Update any frontend applications
- [ ] Update deployment configurations
- [ ] Test full application flow
- [ ] Document new credentials securely
- [ ] Notify team members
- [ ] Schedule old instance deletion

## Notes
_Add any specific notes or issues encountered during migration:_
________________________________________________
________________________________________________
________________________________________________
