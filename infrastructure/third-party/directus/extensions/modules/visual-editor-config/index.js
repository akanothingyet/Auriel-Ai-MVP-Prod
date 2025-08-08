/**
 * Visual Editor Configuration Module for Directus
 * Enables and configures the Visual Editor functionality for Auriel AI video content
 */

export default {
  id: 'visual-editor-config',
  name: 'Visual Editor Configuration',
  icon: 'edit',
  color: '#6366F1',
  routes: [
    {
      name: 'visual-editor-config',
      path: '',
      component: {
        template: `
          <div class="visual-editor-config">
            <div class="header">
              <h1 class="title">Visual Editor Configuration</h1>
              <p class="description">Configure visual editing settings for your video content management system</p>
            </div>

            <div class="config-sections">
              <!-- Website Configuration -->
              <v-card class="section-card">
                <v-card-title>Website Configuration</v-card-title>
                <v-card-text>
                  <div class="config-grid">
                    <div class="config-item">
                      <v-text-field
                        v-model="config.websiteUrl"
                        label="Website URL"
                        hint="URL where your Next.js dashboard is hosted"
                        persistent-hint
                        placeholder="http://localhost:3000"
                        @input="updateConfig"
                      />
                    </div>
                    <div class="config-item">
                      <v-text-field
                        v-model="config.editorPath"
                        label="Editor Path"
                        hint="Path to your video editor page"
                        persistent-hint
                        placeholder="/editor"
                        @input="updateConfig"
                      />
                    </div>
                  </div>
                </v-card-text>
              </v-card>

              <!-- Security Configuration -->
              <v-card class="section-card">
                <v-card-title>Security & CORS</v-card-title>
                <v-card-text>
                  <div class="config-grid">
                    <div class="config-item">
                      <v-switch
                        v-model="config.corsEnabled"
                        label="Enable CORS"
                        hint="Allow cross-origin requests from your frontend"
                        persistent-hint
                        @change="updateConfig"
                      />
                    </div>
                    <div class="config-item">
                      <v-text-field
                        v-model="config.allowedOrigins"
                        label="Allowed Origins"
                        hint="Comma-separated list of allowed origins"
                        persistent-hint
                        placeholder="http://localhost:3000, https://your-domain.com"
                        @input="updateConfig"
                      />
                    </div>
                  </div>
                </v-card-text>
              </v-card>

              <!-- Cache Configuration -->
              <v-card class="section-card">
                <v-card-title>Cache Settings</v-card-title>
                <v-card-text>
                  <div class="config-grid">
                    <div class="config-item">
                      <v-switch
                        v-model="config.cacheEnabled"
                        label="Enable Cache Auto Purge"
                        hint="Automatically purge cache when content changes"
                        persistent-hint
                        @change="updateConfig"
                      />
                    </div>
                    <div class="config-item">
                      <v-text-field
                        v-model="config.cacheTtl"
                        label="Cache TTL (seconds)"
                        hint="Time to live for cached content"
                        persistent-hint
                        type="number"
                        placeholder="300"
                        @input="updateConfig"
                      />
                    </div>
                  </div>
                </v-card-text>
              </v-card>

              <!-- Video Editor Settings -->
              <v-card class="section-card">
                <v-card-title>Video Editor Settings</v-card-title>
                <v-card-text>
                  <div class="config-grid">
                    <div class="config-item">
                      <v-select
                        v-model="config.defaultRenderMode"
                        label="Default Render Mode"
                        hint="How editors should open by default"
                        persistent-hint
                        :items="renderModes"
                        @change="updateConfig"
                      />
                    </div>
                    <div class="config-item">
                      <v-switch
                        v-model="config.livePreview"
                        label="Enable Live Preview"
                        hint="Show changes in real-time as users edit"
                        persistent-hint
                        @change="updateConfig"
                      />
                    </div>
                  </div>
                </v-card-text>
              </v-card>

              <!-- Status and Testing -->
              <v-card class="section-card">
                <v-card-title>Status & Testing</v-card-title>
                <v-card-text>
                  <div class="status-grid">
                    <div class="status-item">
                      <div class="status-indicator" :class="connectionStatus.class">
                        <v-icon>{{ connectionStatus.icon }}</v-icon>
                      </div>
                      <div class="status-text">
                        <div class="status-title">Frontend Connection</div>
                        <div class="status-description">{{ connectionStatus.message }}</div>
                      </div>
                    </div>
                    
                    <div class="status-item">
                      <div class="status-indicator" :class="moduleStatus.class">
                        <v-icon>{{ moduleStatus.icon }}</v-icon>
                      </div>
                      <div class="status-text">
                        <div class="status-title">Visual Editor Module</div>
                        <div class="status-description">{{ moduleStatus.message }}</div>
                      </div>
                    </div>
                  </div>
                  
                  <div class="action-buttons">
                    <v-btn color="primary" @click="testConnection">
                      <v-icon left>wifi</v-icon>
                      Test Connection
                    </v-btn>
                    <v-btn color="secondary" @click="refreshConfig">
                      <v-icon left>refresh</v-icon>
                      Refresh Config
                    </v-btn>
                  </div>
                </v-card-text>
              </v-card>
            </div>

            <!-- Quick Setup Guide -->
            <v-expansion-panels class="setup-guide">
              <v-expansion-panel>
                <v-expansion-panel-header>
                  <div class="guide-header">
                    <v-icon left>help_outline</v-icon>
                    Quick Setup Guide
                  </div>
                </v-expansion-panel-header>
                <v-expansion-panel-content>
                  <div class="setup-steps">
                    <div class="step">
                      <div class="step-number">1</div>
                      <div class="step-content">
                        <h3>Configure Website URL</h3>
                        <p>Enter the URL where your Next.js video dashboard is hosted</p>
                      </div>
                    </div>
                    <div class="step">
                      <div class="step-number">2</div>
                      <div class="step-content">
                        <h3>Enable CORS</h3>
                        <p>Allow your frontend to communicate with Directus by enabling CORS</p>
                      </div>
                    </div>
                    <div class="step">
                      <div class="step-number">3</div>
                      <div class="step-content">
                        <h3>Test Connection</h3>
                        <p>Use the "Test Connection" button to verify everything is working</p>
                      </div>
                    </div>
                    <div class="step">
                      <div class="step-number">4</div>
                      <div class="step-content">
                        <h3>Start Editing</h3>
                        <p>Navigate to your video dashboard and start editing content visually</p>
                      </div>
                    </div>
                  </div>
                </v-expansion-panel-content>
              </v-expansion-panel>
            </v-expansion-panels>
          </div>
        `,
        
        data() {
          return {
            config: {
              websiteUrl: 'http://localhost:3000',
              editorPath: '/editor',
              corsEnabled: true,
              allowedOrigins: 'http://localhost:3000',
              cacheEnabled: true,
              cacheTtl: 300,
              defaultRenderMode: 'drawer',
              livePreview: true
            },
            renderModes: [
              { text: 'Drawer (Side Panel)', value: 'drawer' },
              { text: 'Modal (Popup)', value: 'modal' },
              { text: 'Popover (Tooltip)', value: 'popover' }
            ],
            connectionStatus: {
              class: 'status-unknown',
              icon: 'help_outline',
              message: 'Connection not tested'
            },
            moduleStatus: {
              class: 'status-active',
              icon: 'check_circle',
              message: 'Module loaded successfully'
            }
          };
        },
        
        async mounted() {
          await this.loadConfig();
          await this.checkModuleStatus();
        },
        
        methods: {
          async loadConfig() {
            try {
              // Load configuration from Directus settings
              const response = await this.$api.get('/settings');
              const settings = response.data.data;
              
              // Update config with saved values
              if (settings.visual_editor_config) {
                this.config = { ...this.config, ...settings.visual_editor_config };
              }
            } catch (error) {
              console.error('Failed to load Visual Editor config:', error);
            }
          },
          
          async updateConfig() {
            try {
              // Save configuration to Directus settings
              await this.$api.patch('/settings', {
                visual_editor_config: this.config
              });
              
              // Apply CORS settings
              if (this.config.corsEnabled) {
                await this.applyCorsSettings();
              }
              
              this.$toast.success('Configuration updated successfully');
            } catch (error) {
              console.error('Failed to update config:', error);
              this.$toast.error('Failed to update configuration');
            }
          },
          
          async applyCorsSettings() {
            try {
              const origins = this.config.allowedOrigins
                .split(',')
                .map(origin => origin.trim())
                .filter(Boolean);
                
              // Update CORS settings in Directus
              await this.$api.patch('/settings', {
                cors_enabled: this.config.corsEnabled,
                cors_origin: origins
              });
            } catch (error) {
              console.error('Failed to apply CORS settings:', error);
            }
          },
          
          async testConnection() {
            this.connectionStatus = {
              class: 'status-testing',
              icon: 'sync',
              message: 'Testing connection...'
            };
            
            try {
              // Test connection to the frontend
              const response = await fetch(this.config.websiteUrl + this.config.editorPath, {
                method: 'HEAD',
                mode: 'no-cors'
              });
              
              this.connectionStatus = {
                class: 'status-success',
                icon: 'check_circle',
                message: 'Connection successful'
              };
              
              this.$toast.success('Connection test successful');
            } catch (error) {
              this.connectionStatus = {
                class: 'status-error',
                icon: 'error',
                message: 'Connection failed'
              };
              
              this.$toast.error('Connection test failed');
            }
          },
          
          async refreshConfig() {
            await this.loadConfig();
            await this.checkModuleStatus();
            this.$toast.success('Configuration refreshed');
          },
          
          async checkModuleStatus() {
            try {
              // Check if Visual Editor module is properly loaded
              const extensions = await this.$api.get('/extensions');
              const visualEditorExtension = extensions.data.data.find(
                ext => ext.name === 'visual-editor-config'
              );
              
              if (visualEditorExtension) {
                this.moduleStatus = {
                  class: 'status-success',
                  icon: 'check_circle',
                  message: 'Module active and ready'
                };
              } else {
                this.moduleStatus = {
                  class: 'status-warning',
                  icon: 'warning',
                  message: 'Module needs activation'
                };
              }
            } catch (error) {
              this.moduleStatus = {
                class: 'status-error',
                icon: 'error',
                message: 'Module status unknown'
              };
            }
          }
        }
      }
    }
  ]
};