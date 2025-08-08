# Auriel AI MVP - Complete Migration Guide

## Overview
This guide will help you migrate your Auriel AI MVP project from your personal Supabase account to your friend's Supabase Pro account.

## Prerequisites
- Access to your friend's Supabase Pro account as a developer
- Your new Supabase project URL and keys
- Node.js installed (for MCP server)
- Python 3.8+ installed

## Step-by-Step Migration Process

### Step 1: Get New Supabase Credentials
1. Log into your friend's Supabase dashboard
2. Go to **Settings** → **API**
3. Copy:
   - Project URL (https://xxxxx.supabase.co)
   - Anon/Public Key
   - Service Role Key (keep this secret!)

### Step 2: Create Storage Buckets
In the new Supabase dashboard, go to **Storage** and create these buckets:

1. Click **New bucket** for each:
   - `videos` (Private)
   - `clips` (Public)
   - `thumbnails` (Public)  
   - `training-videos` (Private)
   - `temp` (Private)

### Step 3: Run Database Schema
1. Go to **SQL Editor** in Supabase
2. Create a new query
3. Copy and paste the content from `migration/01_create_schema.sql`
4. Click **Run**

### Step 4: Enable Row Level Security
1. In SQL Editor, create another query
2. Copy and paste the content from `migration/02_rls_policies.sql`
3. Click **Run**

### Step 5: Set Up Storage Policies
1. In SQL Editor, create another query
2. Copy and paste the content from `migration/03_storage_policies.sql`
3. Click **Run**

### Step 6: Update Project Configuration
Run the configuration update script:

```bash
cd migration
python update_config.py
```

Enter your new Supabase credentials when prompted.

### Step 7: Update MCP Server Configuration
1. Navigate to the MCP server directory:
   ```bash
   cd mcp-server
   ```

2. Update the `.env` file with new credentials:
   ```
   SUPABASE_URL=your_new_url
   SUPABASE_ANON_KEY=your_new_anon_key
   SUPABASE_SERVICE_ROLE_KEY=your_new_service_key
   ```

3. Install dependencies (if not already done):
   ```bash
   npm install
   ```

### Step 8: Test the Migration
1. Test MCP connection:
   ```bash
   cd ..
   python test_simple_connection.py
   ```

2. If successful, you should see:
   ```
   ✅ Basic connectivity test passed!
   The core MCP functionality is working correctly.
   ```

### Step 9: Migrate Existing Data (Optional)
If you have data in your old Supabase instance:

1. Export data from old instance:
   - Go to your old Supabase dashboard
   - Use **Table Editor** → Export as CSV for each table
   
2. Import to new instance:
   - Go to new Supabase dashboard
   - Use **Table Editor** → Import CSV

### Step 10: Test Full Functionality
1. Run the AI learning test:
   ```bash
   python test_ai_windows.py
   ```

2. Add a test training video:
   ```bash
   python add_test_video.py
   ```

### Step 11: Update Authentication (if using)
If your app uses Supabase Auth:
1. Update any frontend code with new URL/keys
2. Set up authentication providers in new Supabase dashboard
3. Update redirect URLs if needed

## Troubleshooting

### Common Issues:

1. **"Connection test failed"**
   - Verify credentials are correct
   - Check if MCP server is running
   - Ensure all .env files are updated

2. **"Table does not exist"**
   - Run the schema creation SQL again
   - Check for any errors in SQL execution

3. **"Permission denied"**
   - Ensure RLS policies are applied
   - Verify you're using the correct API keys

4. **Storage bucket errors**
   - Confirm all buckets are created
   - Check storage policies are applied

## Final Checklist
- [ ] All storage buckets created
- [ ] Database schema applied
- [ ] RLS policies enabled
- [ ] Storage policies applied
- [ ] All .env files updated
- [ ] MCP server configured
- [ ] Connection test passed
- [ ] AI learning test passed

## Next Steps
Once migration is complete:
1. Update any deployment configurations
2. Update CI/CD pipelines if applicable
3. Notify team members of new credentials
4. Delete old Supabase project (after confirming everything works)

## Support
If you encounter issues:
1. Check Supabase logs in the dashboard
2. Review error messages carefully
3. Ensure all SQL scripts ran without errors
4. Verify all environment variables are set correctly

Good luck with your migration! 🚀
