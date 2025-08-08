# Legacy Quick Setup - Moved

This file has been consolidated into the unified setup guide.

## New Location
Please use: `/docs/01-getting-started/unified-setup-guide.md`

## Archive Location
Original content moved to: `/docs/archive/legacy/quick-setup.md`

---

# Original Content (DEPRECATED)

# ✅ AURIEL AI - QUICK SETUP CHECKLIST

## 🎯 **For Your Friend Taking Over the Project**

### **📋 PRE-SETUP CHECKLIST**
- [ ] Downloaded/cloned the auriel-ai-mvp repository
- [ ] Have macOS with admin privileges
- [ ] MacBook Pro M4 Max confirmed (optimal performance)
- [ ] Stable internet connection
- [ ] At least 20GB free disk space

### **⚡ 5-MINUTE SETUP**

#### **Step 1: Run Setup Script** *(3 minutes)*
```bash
chmod +x setup_auriel_ai_macos.sh
./setup_auriel_ai_macos.sh
```
- [ ] Homebrew installed
- [ ] Docker Desktop installed and started
- [ ] Python 3.11 + dependencies installed
- [ ] Node.js 20 + MCP CLI installed
- [ ] FFmpeg installed
- [ ] Project structure created

#### **Step 2: Start System** *(1 minute)*
```bash
./start_auriel_ai.sh
```
- [ ] Docker services started
- [ ] PostgreSQL database running
- [ ] Redis cache running
- [ ] Directus CMS accessible
- [ ] MCP server running

#### **Step 3: Verify Access** *(1 minute)*
```
http://localhost:8055/admin
Email: ${LEGACY_ADMIN_EMAIL}
Password: ${LEGACY_ADMIN_PASSWORD}
```
- [ ] Can login to Directus admin
- [ ] Can see Files collection
- [ ] Can see Content > Clips collection
- [ ] Dashboard loads properly

### **🧪 FIRST TEST**

#### **Test Video Processing** *(2 minutes)*
```bash
python generate_clips_consistent.py
```
- [ ] Script runs without errors
- [ ] Downloads source video (105.6 MB)
- [ ] Generates 3 clips successfully
- [ ] Uploads clips to Directus
- [ ] Shows success message with file IDs

#### **Verify Results** *(1 minute)*
- [ ] Go to Directus > Files > See new clip files
- [ ] Open `view-generated-clips.html` > See video playback
- [ ] All clips are 1080x1920 resolution
- [ ] Viral scores displayed correctly

### **🔧 CONFIGURATION VERIFIED**

#### **Fixed Parameters Check**
- [ ] Quality: 80 ✓
- [ ] CRF: 23 ✓
- [ ] Preset: medium ✓
- [ ] All platforms: 1080x1920 (9:16) ✓

#### **Services Health Check**
```bash
docker-compose ps
```
- [ ] postgres: Up and healthy
- [ ] redis: Up and healthy
- [ ] directus: Up and healthy
- [ ] mcp-server: Up and healthy

### **📁 FILE STRUCTURE CONFIRMED**
```
auriel-ai-mvp/
├── .env ✓
├── docker-compose.yml ✓
├── start_auriel_ai.sh ✓
├── stop_auriel_ai.sh ✓
├── generate_clips_consistent.py ✓
├── src/ ✓
├── directus/ ✓
├── mcp-server/ ✓
├── uploads/ ✓
└── *.html (preview files) ✓
```

### **🎮 DAILY WORKFLOW TESTED**

#### **Morning Startup**
- [ ] `./start_auriel_ai.sh` works
- [ ] All services start automatically
- [ ] Can access admin interface
- [ ] No error messages

#### **Video Processing**
- [ ] Can upload new videos to Files
- [ ] Can run clip generation script
- [ ] Can view results in admin
- [ ] Can download generated clips

#### **Evening Shutdown** *(Optional)*
- [ ] `./stop_auriel_ai.sh` works
- [ ] All services stop cleanly
- [ ] No hanging processes

### **📊 SYSTEM STATUS**

#### **✅ READY FOR PRODUCTION**
- [ ] All components installed and configured
- [ ] Test workflow completed successfully
- [ ] Documentation reviewed and understood
- [ ] Access credentials confirmed
- [ ] Development tools available

#### **📈 PERFORMANCE METRICS**
- [ ] Startup time: < 2 minutes
- [ ] Clip generation: ~2 minutes for 3 clips
- [ ] Memory usage: < 8GB total
- [ ] Disk usage: ~500MB for Docker images

### **🆘 TROUBLESHOOTING VERIFIED**

#### **Common Issues Tested**
- [ ] Docker not running → Auto-starts with script
- [ ] Permission issues → Scripts are executable
- [ ] Port conflicts → Uses standard ports (5432, 6379, 8055, 3001)
- [ ] Memory issues → Optimized for 16GB+ systems

#### **Recovery Options Available**
- [ ] `./reset_database.sh` - Fresh database
- [ ] `./view_logs.sh` - Debug information
- [ ] Docker restart commands documented
- [ ] Backup/restore procedures documented

### **🎯 HANDOFF COMPLETE**

#### **Your Friend Now Has**
- [ ] **Working Auriel AI system** on macOS
- [ ] **Complete documentation** for all features
- [ ] **Tested workflow** from upload to clip generation
- [ ] **Development tools** for debugging and maintenance
- [ ] **Consistent processing** with locked parameters
- [ ] **Scalable architecture** ready for enhancements

#### **Next Steps for Development**
- [ ] Read `FRIEND_HANDOFF_GUIDE.md` for detailed overview
- [ ] Explore Directus admin interface
- [ ] Test with custom video content
- [ ] Review processing parameters in `.env`
- [ ] Plan feature enhancements

### **🎉 SUCCESS CRITERIA MET**

✅ **Setup Time:** Under 10 minutes total  
✅ **Zero Manual Configuration:** Everything automated  
✅ **Apple Silicon Optimized:** Native M4 Max performance  
✅ **Production Ready:** Consistent, tested, documented  
✅ **Developer Friendly:** Complete tooling and docs  

**🚀 Your friend is ready to take Auriel AI to the next level!**

---

## 🔥 **POWER USER TIPS**

### **Performance Optimization**
- Docker allocated 8GB RAM minimum
- Use SSD storage for best performance
- Close other applications during processing
- Monitor with Activity Monitor

### **Development Workflow**
- Use VS Code with Docker extension
- Enable Docker BuildKit for faster builds
- Use `docker-compose logs -f` for real-time logs
- Keep `.env` file backed up

### **Security Notes**
- Change default passwords in production
- Use environment-specific `.env` files
- Keep Docker Desktop updated
- Monitor container resource usage

**The system is production-ready and fully documented. Happy coding! 🎬✨**