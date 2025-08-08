# Quick Guide: Sharing Your Docker Setup

## For You (Windows)

1. **Run the packaging script**:
   - Double-click `package-docker.bat` in your project folder
   - OR in terminal: `./package-docker.sh` (if using Git Bash/WSL)

2. **Find the output**:
   - Look for `auriel-docker-setup-[timestamp].zip` in your project folder
   - This contains everything your friend needs

3. **Send to your friend**:
   - Upload to Google Drive, Dropbox, or WeTransfer
   - Share the download link

## For Your Friend

1. **Extract the zip file**

2. **Run setup**:
   - Windows: Double-click `quick-setup.bat`
   - Mac/Linux: Run `./quick-setup.sh`

3. **Edit .env when prompted** with their own values:
   ```
   ADMIN_EMAIL=their-email@example.com
   ADMIN_PASSWORD=their-password
   POSTGRES_PASSWORD=their-db-password
   JWT_SECRET=generate-32-chars-here
   DIRECTUS_KEY=generate-32-chars-here
   DIRECTUS_SECRET=generate-32-chars-here
   ```

4. **Wait 2-3 minutes** for services to start

5. **Access services**:
   - Main App: http://localhost:5003
   - Directus: http://localhost:8055
   - MCP Server: http://localhost:8080

## MCP Setup for Claude

Your friend should configure Claude's MCP settings to connect:
```json
{
  "mcpServers": {
    "auriel-ai": {
      "url": "http://localhost:8080"
    }
  }
}
```

## That's it! 🎉

The packaging scripts handle all the complex parts. Your friend just needs Docker installed and to follow the prompts.