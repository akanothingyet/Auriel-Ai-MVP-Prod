<template>
	<private-view title="Batch Monitor">
		<template #headline>
			<v-breadcrumb :items="[{ name: 'Batch Processing Monitor', to: '/batch-monitor' }]" />
		</template>

		<template #title-outer:prepend>
			<v-button class="header-icon" rounded icon secondary disabled>
				<v-icon name="batch_prediction" />
			</v-button>
		</template>

		<div class="batch-monitor-dashboard">
			<div class="dashboard-header">
				<div class="header-content">
					<h1>Batch Processing Monitor</h1>
					<p>Real-time monitoring of video batch processing jobs</p>
				</div>
				
				<div class="header-controls">
					<v-button @click="refreshData" :loading="loading" icon="refresh">
						Refresh
					</v-button>
				</div>
			</div>

			<div class="dashboard-stats" v-if="stats">
				<div class="stat-card">
					<div class="stat-content">
						<div class="stat-number">{{ stats.activeBatches }}</div>
						<div class="stat-label">Active Batches</div>
					</div>
				</div>
				
				<div class="stat-card">
					<div class="stat-content">
						<div class="stat-number">{{ stats.completedBatches }}</div>
						<div class="stat-label">Completed</div>
					</div>
				</div>
				
				<div class="stat-card">
					<div class="stat-content">
						<div class="stat-number">{{ stats.totalVideosProcessing }}</div>
						<div class="stat-label">Videos Processing</div>
					</div>
				</div>
			</div>

			<div class="batch-list-container">
				<div class="list-header">
					<h2>Recent Batches</h2>
				</div>

				<div v-if="loading && batches.length === 0" class="loading-state">
					<v-progress-circular indeterminate size="64" />
					<p>Loading batch data...</p>
				</div>

				<div v-else-if="batches.length === 0" class="empty-state">
					<v-icon name="batch_prediction" size="64" />
					<h3>No batches found</h3>
					<p>No batch processing jobs have been created yet</p>
				</div>

				<div v-else class="batch-grid">
					<div v-for="batch in batches" :key="batch.id" class="batch-card">
						<div class="batch-header">
							<h3>{{ batch.name || 'Batch #' + batch.id }}</h3>
							<v-chip :class="batch.status" small>{{ batch.status }}</v-chip>
						</div>
						
						<div class="batch-progress">
							<div class="progress-info">
								<span>{{ Math.round(batch.progress || 0) }}% Complete</span>
							</div>
							<v-progress-linear 
								:value="batch.progress || 0" 
								height="8"
							/>
						</div>

						<div class="batch-meta">
							<small>{{ formatDate(batch.created_at) }}</small>
						</div>
					</div>
				</div>
			</div>
		</div>
	</private-view>
</template>

<script>
export default {
	data() {
		return {
			batches: [],
			stats: null,
			loading: true,
		};
	},

	async mounted() {
		await this.loadData();
	},

	methods: {
		async loadData() {
			try {
				this.loading = true;
				
				// Load batch data
				const batchResponse = await this.$api.get('/items/batch_processing_jobs', {
					params: {
						sort: '-created_at',
						limit: 20
					}
				});
				
				this.batches = batchResponse.data.data || [];

				// Load basic stats
				this.stats = {
					activeBatches: this.batches.filter(b => ['processing', 'queued'].includes(b.status)).length,
					completedBatches: this.batches.filter(b => b.status === 'completed').length,
					totalVideosProcessing: this.batches.reduce((sum, b) => sum + (b.video_count || 0), 0)
				};
				
			} catch (error) {
				console.error('Failed to load batch data:', error);
				this.batches = [];
				this.stats = { activeBatches: 0, completedBatches: 0, totalVideosProcessing: 0 };
			} finally {
				this.loading = false;
			}
		},

		async refreshData() {
			await this.loadData();
		},

		formatDate(dateString) {
			if (!dateString) return '';
			return new Date(dateString).toLocaleString();
		}
	}
};
</script>

<style scoped>
.batch-monitor-dashboard {
	padding: 24px;
}

.dashboard-header {
	display: flex;
	justify-content: space-between;
	align-items: center;
	margin-bottom: 32px;
}

.header-content h1 {
	margin: 0 0 8px 0;
	font-size: 32px;
	font-weight: 600;
}

.header-content p {
	margin: 0;
	color: var(--theme--foreground-subdued);
}

.dashboard-stats {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
	gap: 24px;
	margin-bottom: 32px;
}

.stat-card {
	background: var(--theme--background-accent);
	border-radius: 8px;
	padding: 24px;
	text-align: center;
}

.stat-number {
	font-size: 32px;
	font-weight: 600;
	margin-bottom: 8px;
}

.stat-label {
	color: var(--theme--foreground-subdued);
	font-size: 14px;
}

.list-header {
	margin-bottom: 24px;
}

.list-header h2 {
	margin: 0;
	font-size: 24px;
}

.loading-state, .empty-state {
	text-align: center;
	padding: 64px;
	color: var(--theme--foreground-subdued);
}

.batch-grid {
	display: grid;
	grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
	gap: 24px;
}

.batch-card {
	background: var(--theme--background-accent);
	border-radius: 8px;
	padding: 24px;
	border: 1px solid var(--theme--border-color);
}

.batch-header {
	display: flex;
	justify-content: space-between;
	align-items: center;
	margin-bottom: 16px;
}

.batch-header h3 {
	margin: 0;
	font-size: 18px;
}

.batch-progress {
	margin-bottom: 16px;
}

.progress-info {
	display: flex;
	justify-content: space-between;
	margin-bottom: 8px;
	font-size: 14px;
}

.batch-meta {
	color: var(--theme--foreground-subdued);
}
</style>