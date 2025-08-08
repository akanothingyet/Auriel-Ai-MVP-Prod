# 🔧 DIRECTUS FLOWS OPERATIONAL GUIDE

## **🚀 GETTING STARTED**

### **Accessing Flow Management**
1. Navigate to Directus admin panel: `http://localhost:8055/admin`
2. Login with admin credentials
3. Go to **Settings > Flows** to see all active workflows
4. Click on any flow to view configuration and activity logs

### **Flow Status Overview**
- 🟢 **Active:** Flow is running and processing events
- 🔴 **Inactive:** Flow is disabled and not processing events
- 🟡 **Error:** Flow has encountered configuration issues

---

## **⚙️ FLOW OPERATIONS**

### **MOF-001: System Health Dashboard**

**Purpose:** Monitors platform health metrics and sends automatic alerts

**How to Use:**
1. Health metrics are automatically collected by your monitoring systems
2. When metrics exceed thresholds, alerts are sent automatically
3. Critical issues create incidents for tracking

**Manual Testing:**
```sql
-- Test critical alert
INSERT INTO platform_health_metrics 
(metric_category, metric_name, service_name, current_value, threshold_critical, health_status) 
VALUES ('system', 'cpu_usage', 'auriel-ai-app', 98.0, 90.0, 'critical');
```

**Monitoring:**
- Check **Settings > Flows > System Health Monitoring > Activity**
- Review incident creation in the incidents collection
- Verify alert delivery in alert_delivery_logs

---

### **UMF-001: User Registration Workflow**

**Purpose:** Automates user onboarding with preferences and notifications

**How to Use:**
1. New users are automatically processed when created
2. Default preferences are set up automatically
3. Welcome emails are sent (when email service is configured)
4. Analytics tracking begins immediately

**Manual Testing:**
```sql
-- Test user registration
INSERT INTO users (email, metadata) 
VALUES ('newuser@example.com', '{"name": "New User", "source": "web"}');
```

**Monitoring:**
- Check user_preferences for new preference records
- Review user_analytics for tracking initialization
- Verify flow activity in Directus admin

---

### **CMF-001: Video Upload Validation**

**Purpose:** Validates uploaded videos and initiates AI processing

**How to Use:**
1. Videos are automatically validated when uploaded
2. Technical checks are performed (when AI service is available)
3. Content moderation records are created
4. AI processing is triggered for valid videos

**Manual Testing:**
```sql
-- Test video upload
INSERT INTO videos (title, original_filename, storage_path, user_id, status) 
VALUES ('Test Video', 'test.mp4', '/uploads/test.mp4', [user_id], 'queued');
```

**Monitoring:**
- Check content_moderation for validation records
- Review video status changes
- Monitor AI processing initiation

---

### **COF-001: Real-time Alert System**

**Purpose:** Delivers multi-channel alerts for critical events

**How to Use:**
1. Automatically triggers when health metrics change status
2. Routes alerts based on severity level
3. Sends to multiple channels (email, Slack, SMS when configured)
4. Logs all delivery attempts

**Manual Testing:**
```sql
-- Test alert trigger
UPDATE platform_health_metrics 
SET health_status = 'critical', current_value = 99.0 
WHERE metric_name = 'cpu_usage';
```

**Monitoring:**
- Check alert_delivery_logs for delivery status
- Review flow activity for alert routing
- Verify external service delivery (when configured)

---

### **INF-001: Webhook Delivery Management**

**Purpose:** Ensures reliable webhook delivery to external systems

**How to Use:**
1. Automatically triggers for all database events
2. Checks for active webhook subscriptions
3. Delivers standardized payloads
4. Handles retries and failures

**Manual Configuration:**
```sql
-- Add webhook subscription
INSERT INTO webhook_subscriptions (endpoint_url, event_types, is_active) 
VALUES ('https://your-api.com/webhooks', ARRAY['items.create', 'items.update'], true);
```

**Monitoring:**
- Check webhook_delivery_logs for delivery status
- Review subscription configuration
- Monitor retry attempts and failures

---

### **BPF-001: Content Approval Chain**

**Purpose:** Routes content through appropriate approval workflows

**How to Use:**
1. Automatically triggers when content moderation status changes
2. Routes based on severity level
3. Assigns to appropriate review teams
4. Updates content status based on decisions

**Manual Testing:**
```sql
-- Test approval workflow
UPDATE content_moderation 
SET moderation_status = 'pending_approval', safety_score = 0.3 
WHERE video_id = [video_id];
```

**Monitoring:**
- Check reviewer assignment notifications
- Review approval decision outcomes
- Monitor escalation pathways

---

## **🔧 CONFIGURATION MANAGEMENT**

### **Flow Customization**

**Editing Flows:**
1. Go to Settings > Flows > [Flow Name]
2. Click "Edit" to modify flow configuration
3. Adjust triggers, conditions, or operations as needed
4. Save changes and test thoroughly

**Common Customizations:**
- **Notification URLs:** Update external service endpoints
- **Threshold Values:** Adjust alert sensitivity
- **Approval Routing:** Modify reviewer assignment logic
- **Retry Logic:** Configure webhook retry parameters

### **Environment Variables**

**Required Configuration:**
```bash
# Update these in your environment
DIRECTUS_URL=http://localhost:8055
AI_ORCHESTRATION_URL=http://ai-orchestration:8001
NOTIFICATION_SERVICE_URL=http://notification-service:8002
EMAIL_SERVICE_URL=http://email-service:8003

# Add authentication tokens
DIRECTUS_TOKEN=[your_admin_token]
WEBHOOK_SECRET=[your_webhook_secret]
```

---

## **📊 MONITORING & ANALYTICS**

### **Flow Performance Dashboard**

**Key Metrics to Monitor:**
- Flow execution success rate (target: >99%)
- Average execution time (target: <5 seconds)
- Error frequency (target: <1%)
- External service response times

**Accessing Metrics:**
1. Settings > Flows > [Flow Name] > Activity
2. Review execution logs and timing
3. Check error rates and patterns
4. Monitor external service reliability

### **Health Checks**

**Daily Checks:**
- [ ] All flows showing "Active" status
- [ ] No critical errors in flow logs
- [ ] External services responding normally
- [ ] Alert delivery functioning

**Weekly Checks:**
- [ ] Review flow performance metrics
- [ ] Check webhook delivery success rates
- [ ] Verify incident resolution times
- [ ] Update external service configurations

---

## **🚨 TROUBLESHOOTING**

### **Flow Not Executing**

**Symptoms:** Events occur but flow doesn't trigger

**Diagnostics:**
1. Check flow status (active/inactive)
2. Verify trigger configuration matches events
3. Review database permissions
4. Check flow conditions and filters

**Solutions:**
- Activate disabled flows
- Adjust trigger event types
- Update condition filters
- Restart Directus service if needed

### **External Service Failures**

**Symptoms:** Flow executes but external calls fail

**Diagnostics:**
1. Check service URLs and connectivity
2. Verify authentication tokens
3. Review service logs for errors
4. Test endpoint availability

**Solutions:**
- Update service URLs in environment variables
- Refresh authentication tokens
- Check network connectivity
- Implement fallback mechanisms

### **Performance Issues**

**Symptoms:** Flows taking too long to execute

**Diagnostics:**
1. Review flow execution logs
2. Check database query performance
3. Monitor external service response times
4. Analyze flow complexity

**Solutions:**
- Optimize database queries
- Implement async operations
- Reduce external service calls
- Simplify flow logic

### **Alert Delivery Problems**

**Symptoms:** Alerts not reaching intended recipients

**Diagnostics:**
1. Check notification service configuration
2. Verify recipient addresses
3. Review delivery logs
4. Test service connectivity

**Solutions:**
- Update notification service settings
- Verify email/SMS configurations
- Check spam filters and deliverability
- Implement backup notification channels

---

## **🔒 SECURITY CONSIDERATIONS**

### **Access Control**
- Flows inherit Directus user permissions
- Sensitive operations require elevated privileges
- API keys stored securely in environment variables
- Webhook signatures verify payload authenticity

### **Data Protection**
- All flow operations logged for audit trails
- Sensitive data excluded from external payloads
- Encryption used for data in transit
- Regular security audits recommended

### **Best Practices**
- Use least-privilege principle for API access
- Regularly rotate API keys and tokens
- Monitor for unusual flow activity
- Implement rate limiting for external services

---

## **📈 OPTIMIZATION TIPS**

### **Performance Optimization**
- Use async operations for non-critical processes
- Implement caching for frequently accessed data
- Batch operations when possible
- Monitor and optimize database queries

### **Reliability Improvements**
- Implement circuit breaker patterns for external services
- Use exponential backoff for retry logic
- Set appropriate timeout values
- Monitor and alert on service degradation

### **Scalability Planning**
- Design flows for horizontal scaling
- Use message queues for high-volume events
- Implement proper error handling and recovery
- Plan for increased load and complexity

---

## **📞 SUPPORT & MAINTENANCE**

### **Regular Maintenance Tasks**

**Monthly:**
- Review flow performance metrics
- Update external service configurations
- Check webhook subscription health
- Audit security configurations

**Quarterly:**
- Comprehensive flow testing
- Performance optimization review
- Security audit and updates
- Documentation updates

### **Getting Help**

**Internal Resources:**
- Flow configuration files in `/flows/` directory
- Implementation report: `FLOW_IMPLEMENTATION_REPORT.md`
- Rollback procedures: `ROLLBACK_PROCEDURES.md`

**External Resources:**
- Directus Flows documentation
- API endpoint documentation
- External service status pages
- Community forums and support

---

**✅ Your Directus Flows are now operational and ready for production use. Monitor regularly and optimize as needed for best performance.**