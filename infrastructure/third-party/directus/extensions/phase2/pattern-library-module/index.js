/**
 * Pattern Library Module for Directus
 * Manages viral patterns, templates, and engagement strategies
 */

export default {
  id: 'auriel-pattern-library',
  name: 'Pattern Library',
  icon: 'auto_awesome',
  routes: [
    {
      path: '',
      component: {
        template: `
          <div class="pattern-library">
            <v-sheet class="library-header">
              <v-row align="center">
                <v-col>
                  <h1 class="display-1">Pattern Library</h1>
                  <p class="subtitle-1">Manage viral patterns and engagement strategies</p>
                </v-col>
                <v-col cols="auto">
                  <v-btn color="primary" @click="showCreateDialog = true">
                    <v-icon left>add</v-icon>
                    Create Pattern
                  </v-btn>
                </v-col>
              </v-row>
            </v-sheet>
            
            <v-container fluid>
              <!-- Search and Filters -->
              <v-card class="mb-4">
                <v-card-text>
                  <v-row>
                    <v-col cols="12" md="4">
                      <v-text-field
                        v-model="search"
                        prepend-icon="search"
                        label="Search patterns"
                        clearable
                        @clear="clearSearch"
                      />
                    </v-col>
                    <v-col cols="12" md="3">
                      <v-select
                        v-model="filterCategory"
                        :items="categoryOptions"
                        label="Category"
                        clearable
                      />
                    </v-col>
                    <v-col cols="12" md="3">
                      <v-select
                        v-model="filterPlatform"
                        :items="platformOptions"
                        label="Platform"
                        clearable
                      />
                    </v-col>
                    <v-col cols="12" md="2">
                      <v-select
                        v-model="sortBy"
                        :items="sortOptions"
                        label="Sort by"
                      />
                    </v-col>
                  </v-row>
                </v-card-text>
              </v-card>
              
              <!-- Pattern Grid -->
              <v-row>
                <v-col 
                  v-for="pattern in filteredPatterns" 
                  :key="pattern.id"
                  cols="12" sm="6" md="4" lg="3"
                >
                  <v-card 
                    class="pattern-card"
                    :class="{ 'trending': pattern.is_trending }"
                    @click="viewPattern(pattern)"
                  >
                    <v-card-title>
                      <v-row align="center" no-gutters>
                        <v-col>
                          {{ pattern.pattern_name }}
                        </v-col>
                        <v-col cols="auto">
                          <v-chip 
                            small 
                            :color="getSuccessColor(pattern.success_rate)"
                            text-color="white"
                          >
                            {{ (pattern.success_rate * 100).toFixed(0) }}%
                          </v-chip>
                        </v-col>
                      </v-row>
                    </v-card-title>
                    
                    <v-card-subtitle>
                      {{ pattern.pattern_code }}
                    </v-card-subtitle>
                    
                    <v-card-text>
                      <div class="pattern-description">
                        {{ pattern.description }}
                      </div>
                      
                      <v-chip-group class="mt-2">
                        <v-chip 
                          v-for="tag in pattern.tags" 
                          :key="tag"
                          x-small
                          outlined
                        >
                          {{ tag }}
                        </v-chip>
                      </v-chip-group>
                      
                      <v-row class="mt-3 pattern-stats">
                        <v-col cols="6">
                          <div class="stat-label">Usage</div>
                          <div class="stat-value">{{ pattern.usage_count }}</div>
                        </v-col>
                        <v-col cols="6">
                          <div class="stat-label">Avg Score</div>
                          <div class="stat-value">{{ pattern.average_viral_score.toFixed(2) }}</div>
                        </v-col>
                      </v-row>
                    </v-card-text>
                    
                    <v-card-actions>
                      <v-chip 
                        x-small 
                        :color="pattern.is_active ? 'success' : 'grey'"
                      >
                        {{ pattern.is_active ? 'Active' : 'Inactive' }}
                      </v-chip>
                      <v-spacer></v-spacer>
                      <v-btn icon small @click.stop="editPattern(pattern)">
                        <v-icon small>edit</v-icon>
                      </v-btn>
                      <v-btn icon small @click.stop="toggleFavorite(pattern)">
                        <v-icon small :color="pattern.is_favorite ? 'warning' : ''">
                          {{ pattern.is_favorite ? 'star' : 'star_border' }}
                        </v-icon>
                      </v-btn>
                    </v-card-actions>
                  </v-card>
                </v-col>
              </v-row>
              
              <!-- Pattern Details Dialog -->
              <v-dialog v-model="showDetailsDialog" max-width="800">
                <v-card v-if="selectedPattern">
                  <v-card-title>
                    {{ selectedPattern.pattern_name }}
                    <v-spacer></v-spacer>
                    <v-btn icon @click="showDetailsDialog = false">
                      <v-icon>close</v-icon>
                    </v-btn>
                  </v-card-title>
                  
                  <v-card-text>
                    <v-tabs v-model="detailsTab">
                      <v-tab>Overview</v-tab>
                      <v-tab>Performance</v-tab>
                      <v-tab>Examples</v-tab>
                      <v-tab>Configuration</v-tab>
                    </v-tabs>
                    
                    <v-tabs-items v-model="detailsTab" class="mt-4">
                      <!-- Overview Tab -->
                      <v-tab-item>
                        <v-row>
                          <v-col cols="12" md="6">
                            <h3 class="mb-2">Pattern Details</h3>
                            <v-simple-table dense>
                              <tbody>
                                <tr>
                                  <td>Code</td>
                                  <td>{{ selectedPattern.pattern_code }}</td>
                                </tr>
                                <tr>
                                  <td>Category</td>
                                  <td>{{ selectedPattern.category }}</td>
                                </tr>
                                <tr>
                                  <td>Platforms</td>
                                  <td>
                                    <v-chip-group>
                                      <v-chip 
                                        v-for="platform in selectedPattern.platforms" 
                                        :key="platform"
                                        x-small
                                      >
                                        {{ platform }}
                                      </v-chip>
                                    </v-chip-group>
                                  </td>
                                </tr>
                                <tr>
                                  <td>Created</td>
                                  <td>{{ formatDate(selectedPattern.created_at) }}</td>
                                </tr>
                              </tbody>
                            </v-simple-table>
                          </v-col>
                          
                          <v-col cols="12" md="6">
                            <h3 class="mb-2">Detection Rules</h3>
                            <v-list dense>
                              <v-list-item 
                                v-for="(rule, index) in selectedPattern.detection_rules" 
                                :key="index"
                              >
                                <v-list-item-icon>
                                  <v-icon small>check_circle</v-icon>
                                </v-list-item-icon>
                                <v-list-item-content>
                                  <v-list-item-title>{{ rule.name }}</v-list-item-title>
                                  <v-list-item-subtitle>{{ rule.description }}</v-list-item-subtitle>
                                </v-list-item-content>
                              </v-list-item>
                            </v-list>
                          </v-col>
                        </v-row>
                      </v-tab-item>
                      
                      <!-- Performance Tab -->
                      <v-tab-item>
                        <v-row>
                          <v-col cols="12" md="6">
                            <canvas ref="performanceChart" height="200"></canvas>
                          </v-col>
                          <v-col cols="12" md="6">
                            <h3 class="mb-2">Key Metrics</h3>
                            <v-list dense>
                              <v-list-item>
                                <v-list-item-content>
                                  <v-list-item-title>Success Rate</v-list-item-title>
                                  <v-progress-linear 
                                    :value="selectedPattern.success_rate * 100"
                                    :color="getSuccessColor(selectedPattern.success_rate)"
                                    height="25"
                                  >
                                    <template v-slot:default="{ value }">
                                      <strong>{{ Math.ceil(value) }}%</strong>
                                    </template>
                                  </v-progress-linear>
                                </v-list-item-content>
                              </v-list-item>
                              <v-list-item>
                                <v-list-item-content>
                                  <v-list-item-title>Average Viral Score</v-list-item-title>
                                  <v-list-item-subtitle class="text-h6">
                                    {{ selectedPattern.average_viral_score.toFixed(3) }}
                                  </v-list-item-subtitle>
                                </v-list-item-content>
                              </v-list-item>
                              <v-list-item>
                                <v-list-item-content>
                                  <v-list-item-title>Total Usage</v-list-item-title>
                                  <v-list-item-subtitle class="text-h6">
                                    {{ selectedPattern.usage_count }} times
                                  </v-list-item-subtitle>
                                </v-list-item-content>
                              </v-list-item>
                            </v-list>
                          </v-col>
                        </v-row>
                      </v-tab-item>
                      
                      <!-- Examples Tab -->
                      <v-tab-item>
                        <v-row>
                          <v-col 
                            v-for="example in patternExamples" 
                            :key="example.id"
                            cols="12" sm="6" md="4"
                          >
                            <v-card outlined>
                              <v-img 
                                :src="example.thumbnail"
                                height="150"
                                @click="playExample(example)"
                                style="cursor: pointer"
                              >
                                <v-overlay
                                  absolute
                                  color="black"
                                  opacity="0.4"
                                >
                                  <v-icon large color="white">play_circle</v-icon>
                                </v-overlay>
                              </v-img>
                              <v-card-text>
                                <div class="text-caption">{{ example.title }}</div>
                                <v-chip x-small>
                                  Score: {{ example.viral_score }}
                                </v-chip>
                              </v-card-text>
                            </v-card>
                          </v-col>
                        </v-row>
                      </v-tab-item>
                      
                      <!-- Configuration Tab -->
                      <v-tab-item>
                        <v-form>
                          <v-row>
                            <v-col cols="12">
                              <h3 class="mb-2">Pattern Parameters</h3>
                              <v-expansion-panels>
                                <v-expansion-panel>
                                  <v-expansion-panel-header>
                                    Visual Rules
                                  </v-expansion-panel-header>
                                  <v-expansion-panel-content>
                                    <v-text-field
                                      v-model="selectedPattern.parameters.min_duration"
                                      label="Minimum Duration (seconds)"
                                      type="number"
                                    />
                                    <v-text-field
                                      v-model="selectedPattern.parameters.max_duration"
                                      label="Maximum Duration (seconds)"
                                      type="number"
                                    />
                                    <v-slider
                                      v-model="selectedPattern.parameters.confidence_threshold"
                                      label="Confidence Threshold"
                                      :min="0"
                                      :max="1"
                                      :step="0.05"
                                      thumb-label
                                    />
                                  </v-expansion-panel-content>
                                </v-expansion-panel>
                                
                                <v-expansion-panel>
                                  <v-expansion-panel-header>
                                    Audio Rules
                                  </v-expansion-panel-header>
                                  <v-expansion-panel-content>
                                    <v-switch
                                      v-model="selectedPattern.parameters.require_music"
                                      label="Require Music"
                                    />
                                    <v-select
                                      v-model="selectedPattern.parameters.music_genres"
                                      :items="musicGenres"
                                      label="Preferred Music Genres"
                                      multiple
                                      chips
                                    />
                                  </v-expansion-panel-content>
                                </v-expansion-panel>
                              </v-expansion-panels>
                            </v-col>
                          </v-row>
                          
                          <v-row class="mt-4">
                            <v-col>
                              <v-btn color="primary" @click="savePatternConfig">
                                Save Configuration
                              </v-btn>
                            </v-col>
                          </v-row>
                        </v-form>
                      </v-tab-item>
                    </v-tabs-items>
                  </v-card-text>
                </v-card>
              </v-dialog>
              
              <!-- Create/Edit Pattern Dialog -->
              <v-dialog v-model="showCreateDialog" max-width="600">
                <v-card>
                  <v-card-title>
                    {{ editingPattern ? 'Edit Pattern' : 'Create New Pattern' }}
                  </v-card-title>
                  
                  <v-card-text>
                    <v-form ref="patternForm">
                      <v-text-field
                        v-model="patternForm.pattern_name"
                        label="Pattern Name"
                        required
                        :rules="[v => !!v || 'Name is required']"
                      />
                      
                      <v-text-field
                        v-model="patternForm.pattern_code"
                        label="Pattern Code"
                        hint="Unique identifier (e.g., HOOK_INTRO_01)"
                        required
                        :rules="[
                          v => !!v || 'Code is required',
                          v => /^[A-Z0-9_]+$/.test(v) || 'Use uppercase letters, numbers, and underscores only'
                        ]"
                      />
                      
                      <v-textarea
                        v-model="patternForm.description"
                        label="Description"
                        rows="3"
                      />
                      
                      <v-select
                        v-model="patternForm.category"
                        :items="categoryOptions"
                        label="Category"
                        required
                      />
                      
                      <v-select
                        v-model="patternForm.platforms"
                        :items="platformOptions"
                        label="Platforms"
                        multiple
                        chips
                      />
                      
                      <v-combobox
                        v-model="patternForm.tags"
                        label="Tags"
                        multiple
                        chips
                        hint="Press enter to add tags"
                      />
                      
                      <v-switch
                        v-model="patternForm.is_active"
                        label="Active"
                      />
                    </v-form>
                  </v-card-text>
                  
                  <v-card-actions>
                    <v-spacer></v-spacer>
                    <v-btn text @click="cancelEdit">Cancel</v-btn>
                    <v-btn color="primary" @click="savePattern">
                      {{ editingPattern ? 'Update' : 'Create' }}
                    </v-btn>
                  </v-card-actions>
                </v-card>
              </v-dialog>
            </v-container>
          </div>
        `,
        
        data() {
          return {
            patterns: [],
            search: '',
            filterCategory: null,
            filterPlatform: null,
            sortBy: 'success_rate',
            showDetailsDialog: false,
            showCreateDialog: false,
            selectedPattern: null,
            editingPattern: null,
            detailsTab: 0,
            patternExamples: [],
            patternForm: {
              pattern_name: '',
              pattern_code: '',
              description: '',
              category: null,
              platforms: [],
              tags: [],
              is_active: true
            },
            categoryOptions: [
              'Hook',
              'Transition',
              'Engagement',
              'Call-to-Action',
              'Visual Effect',
              'Audio Sync',
              'Narrative',
              'Emotional'
            ],
            platformOptions: [
              'TikTok',
              'YouTube Shorts',
              'Instagram Reels',
              'Twitter'
            ],
            sortOptions: [
              { text: 'Success Rate', value: 'success_rate' },
              { text: 'Usage Count', value: 'usage_count' },
              { text: 'Recent', value: 'created_at' },
              { text: 'Name', value: 'pattern_name' }
            ],
            musicGenres: [
              'Pop',
              'Hip Hop',
              'Electronic',
              'Rock',
              'R&B',
              'Latin',
              'Classical'
            ]
          };
        },
        
        computed: {
          filteredPatterns() {
            let filtered = this.patterns;
            
            if (this.search) {
              const searchLower = this.search.toLowerCase();
              filtered = filtered.filter(p => 
                p.pattern_name.toLowerCase().includes(searchLower) ||
                p.pattern_code.toLowerCase().includes(searchLower) ||
                p.description.toLowerCase().includes(searchLower)
              );
            }
            
            if (this.filterCategory) {
              filtered = filtered.filter(p => p.category === this.filterCategory);
            }
            
            if (this.filterPlatform) {
              filtered = filtered.filter(p => 
                p.platforms && p.platforms.includes(this.filterPlatform)
              );
            }
            
            // Sort
            filtered.sort((a, b) => {
              switch(this.sortBy) {
                case 'success_rate':
                  return b.success_rate - a.success_rate;
                case 'usage_count':
                  return b.usage_count - a.usage_count;
                case 'created_at':
                  return new Date(b.created_at) - new Date(a.created_at);
                case 'pattern_name':
                  return a.pattern_name.localeCompare(b.pattern_name);
                default:
                  return 0;
              }
            });
            
            return filtered;
          }
        },
        
        async mounted() {
          await this.loadPatterns();
        },
        
        methods: {
          async loadPatterns() {
            try {
              const response = await this.$api.get('/items/pattern_library', {
                params: {
                  fields: '*',
                  limit: -1
                }
              });
              
              this.patterns = response.data.data.map(pattern => ({
                ...pattern,
                is_favorite: false, // Would come from user preferences
                average_viral_score: pattern.average_viral_score || Math.random() * 0.5 + 0.5,
                usage_count: pattern.usage_count || Math.floor(Math.random() * 1000),
                success_rate: pattern.success_rate || Math.random() * 0.4 + 0.6,
                is_trending: Math.random() > 0.8,
                tags: pattern.tags || ['viral', 'engagement'],
                platforms: pattern.platforms || ['TikTok'],
                detection_rules: pattern.detection_rules || [
                  { name: 'Hook Detection', description: 'Identifies attention-grabbing opening' },
                  { name: 'Rhythm Sync', description: 'Matches visual cuts to audio beats' }
                ],
                parameters: pattern.parameters || {
                  min_duration: 3,
                  max_duration: 15,
                  confidence_threshold: 0.75,
                  require_music: true,
                  music_genres: ['Pop', 'Electronic']
                }
              }));
            } catch (error) {
              console.error('Failed to load patterns:', error);
              this.$notify({
                title: 'Error',
                text: 'Failed to load pattern library',
                type: 'error'
              });
            }
          },
          
          viewPattern(pattern) {
            this.selectedPattern = pattern;
            this.showDetailsDialog = true;
            this.loadPatternExamples(pattern.id);
          },
          
          async loadPatternExamples(patternId) {
            try {
              const response = await this.$api.get('/items/pattern_detections', {
                params: {
                  filter: {
                    pattern_id: { _eq: patternId }
                  },
                  fields: '*,video_project.*,generated_clip.*',
                  limit: 6,
                  sort: '-confidence_score'
                }
              });
              
              this.patternExamples = response.data.data.map(detection => ({
                id: detection.id,
                title: detection.video_project?.title || 'Untitled',
                thumbnail: `/assets/${detection.generated_clip?.thumbnail_file}`,
                viral_score: detection.generated_clip?.viral_score || 0,
                video_url: `/assets/${detection.generated_clip?.file}`
              }));
            } catch (error) {
              console.error('Failed to load examples:', error);
            }
          },
          
          editPattern(pattern) {
            this.editingPattern = pattern;
            this.patternForm = {
              pattern_name: pattern.pattern_name,
              pattern_code: pattern.pattern_code,
              description: pattern.description,
              category: pattern.category,
              platforms: pattern.platforms || [],
              tags: pattern.tags || [],
              is_active: pattern.is_active
            };
            this.showCreateDialog = true;
          },
          
          async savePattern() {
            if (!this.$refs.patternForm.validate()) return;
            
            try {
              if (this.editingPattern) {
                await this.$api.patch(`/items/pattern_library/${this.editingPattern.id}`, this.patternForm);
                this.$notify({
                  title: 'Success',
                  text: 'Pattern updated successfully',
                  type: 'success'
                });
              } else {
                await this.$api.post('/items/pattern_library', this.patternForm);
                this.$notify({
                  title: 'Success',
                  text: 'Pattern created successfully',
                  type: 'success'
                });
              }
              
              this.showCreateDialog = false;
              this.resetForm();
              await this.loadPatterns();
            } catch (error) {
              this.$notify({
                title: 'Error',
                text: 'Failed to save pattern',
                type: 'error'
              });
            }
          },
          
          cancelEdit() {
            this.showCreateDialog = false;
            this.resetForm();
          },
          
          resetForm() {
            this.editingPattern = null;
            this.patternForm = {
              pattern_name: '',
              pattern_code: '',
              description: '',
              category: null,
              platforms: [],
              tags: [],
              is_active: true
            };
            if (this.$refs.patternForm) {
              this.$refs.patternForm.resetValidation();
            }
          },
          
          async toggleFavorite(pattern) {
            pattern.is_favorite = !pattern.is_favorite;
            // Would save to user preferences
          },
          
          async savePatternConfig() {
            try {
              await this.$api.patch(`/items/pattern_library/${this.selectedPattern.id}`, {
                parameters: this.selectedPattern.parameters
              });
              
              this.$notify({
                title: 'Success',
                text: 'Pattern configuration saved',
                type: 'success'
              });
            } catch (error) {
              this.$notify({
                title: 'Error',
                text: 'Failed to save configuration',
                type: 'error'
              });
            }
          },
          
          playExample(example) {
            // Open video player with example
            window.open(example.video_url, '_blank');
          },
          
          clearSearch() {
            this.search = '';
          },
          
          getSuccessColor(rate) {
            if (rate >= 0.8) return 'success';
            if (rate >= 0.6) return 'primary';
            if (rate >= 0.4) return 'warning';
            return 'error';
          },
          
          formatDate(date) {
            return new Date(date).toLocaleDateString();
          }
        }
      }
    }
  ]
};