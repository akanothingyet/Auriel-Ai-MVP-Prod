# ✅ Auriel AI Docker Deployment Checklist for Mac

**Name:** _________________ **Date:** _________________ **Start Time:** _______

---

## 📋 Pre-Flight Checklist

- [ ] Mac running macOS 11 or later
- [ ] At least 8GB RAM available
- [ ] 20GB free disk space
- [ ] Admin password ready
- [ ] Internet connection stable
- [ ] Downloaded `auriel-ai-docker-package-mac-complete.zip`

---

## 🐳 Phase 1: Docker Desktop Installation

- [ ] Downloaded Docker Desktop from docker.com
- [ ] Chose correct version (Apple Silicon or Intel)
- [ ] Installed Docker Desktop
- [ ] Docker Desktop is running (whale icon in menu bar)
- [ ] Configured Docker resources:
  - [ ] Memory: 4GB minimum
  - [ ] CPUs: 2 minimum
  - [ ] Applied settings

**Docker Version:** _______________

---

## 📦 Phase 2: Package Setup

- [ ] Opened Terminal
- [ ] Navigated to Downloads: `cd ~/Downloads`
- [ ] Extracted package: `unzip auriel-ai-docker-package-mac-complete.zip`
- [ ] Entered directory: `cd auriel-ai-docker-package-mac`
- [ ] Made scripts executable: `chmod +x *.sh`
- [ ] Verified files exist: `ls -la`

---

## 🔐 Phase 3: Environment Configuration

- [ ] Started setup: `./setup-docker.sh`
- [ ] Docker check passed
- [ ] `.env` file created
- [ ] Updated passwords in `.env`:
  - [ ] POSTGRES_PASSWORD: ________________
  - [ ] REDIS_PASSWORD: ________________
  - [ ] ADMIN_EMAIL: ________________
  - [ ] ADMIN_PASSWORD: ________________
  - [ ] GRAFANA_ADMIN_PASSWORD: ________________
  - [ ] JWT_SECRET: ________________
- [ ] Saved `.env` file
- [ ] Continued setup

---

## 🚀 Phase 4: Service Deployment

- [ ] Selected deployment type (1 for Production)
- [ ] Docker images downloading started
- [ ] All images pulled successfully:
  - [ ] postgres:15-alpine
  - [ ] redis:7.2-alpine
  - [ ] nginx:alpine
  - [ ] kong:2.8.1
  - [ ] directus/directus:10.13.1
  - [ ] grafana/grafana:10.2.2
  - [ ] prometheus:v2.48.0
  - [ ] Other images
- [ ] Docker volumes created
- [ ] Services started
- [ ] No error messages

**Time for download:** _______ minutes

---

## ✅ Phase 5: Verification

- [ ] Ran `docker ps` - shows running containers
- [ ] Container count: _______ (should be ~15)
- [ ] Ran `./troubleshoot.sh`
- [ ] Health checks:
  - [ ] PostgreSQL: Healthy
  - [ ] Redis nodes: Healthy
  - [ ] Directus: Running
  - [ ] NGINX: Healthy
  - [ ] Kong: Healthy
  - [ ] Prometheus: Healthy
  - [ ] Grafana: Healthy

---

## 🌐 Phase 6: Web Interface Access

- [ ] Directus CMS (http://localhost:8055)
  - [ ] Page loads
  - [ ] Can see login screen
- [ ] Grafana (http://localhost:3001)
  - [ ] Page loads
  - [ ] Can see login screen
  - [ ] Login works (admin/password)
- [ ] Prometheus (http://localhost:9090)
  - [ ] Page loads
  - [ ] Can see interface

---

## 🔧 Phase 7: Troubleshooting (if needed)

Issues encountered:
- [ ] Port conflicts - Fixed with: ________________
- [ ] Auth service restarting - Fixed with: ________________
- [ ] Database connection - Fixed with: ________________
- [ ] Other: ________________

---

## 📊 Phase 8: Final Status

- [ ] All services running
- [ ] No containers restarting
- [ ] Web interfaces accessible
- [ ] Passwords documented securely
- [ ] Quick reference card saved

**End Time:** _______ **Total Duration:** _______

---

## 📝 Notes

_Use this space for any notes, issues, or observations:_

________________________________________________
________________________________________________
________________________________________________
________________________________________________

---

## 🎯 Next Steps

- [ ] Document all passwords securely
- [ ] Share success confirmation
- [ ] Set up application layer
- [ ] Configure monitoring alerts
- [ ] Schedule backup strategy

---

## 🏆 Deployment Complete!

**Signature:** _________________ **Date/Time:** _________________

---

### Support Information
If issues persist after troubleshooting:
1. Run: `./troubleshoot.sh > diagnostic-report.txt`
2. Save this completed checklist
3. Contact support with both files