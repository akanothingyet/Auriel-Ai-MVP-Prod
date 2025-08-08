# Project Plan: Update Chart Colors to Use Design System

## Objective
Update all chart instances in desktop-app/src/index.html to use the design system colors from ChartConfig instead of hardcoded RGB values.

## Todo Items

- [x] Update dashboard charts (videos, clips, average views, total views)
- [x] Update analytics charts (retention, watch time, length distribution, hook effectiveness)
- [x] Update demographics charts (age distribution, gender distribution)
- [x] Update geography and device charts
- [x] Update sentiment analysis chart
- [x] Update quality metrics chart
- [x] Update A/B testing chart
- [x] Update optimization charts (hook rate, video length)
- [x] Update system monitoring charts (API response time, model accuracy)
- [x] Update storage visualization chart
- [x] Replace all hardcoded rgb() and rgba() color values with ChartConfig references
- [x] Ensure all charts use the appropriate helper functions from chart-config.js

## Changes Required

### Color Replacements
- `rgb(139, 92, 246)` → `ChartConfig.colors.chart.primary`
- `rgba(139, 92, 246, 0.1)` → Use with ChartConfig.createGradient() or add opacity
- `rgb(124, 58, 237)` → `ChartConfig.colors.primary[2]` (violet-600)
- `rgb(156, 163, 175)` → `ChartConfig.colors.status.info` or appropriate secondary color
- `rgb(239, 68, 68)` → `ChartConfig.colors.status.danger`

### Pattern Updates
- Use `ChartConfig.getDatasetStyle()` for consistent dataset styling
- Use `ChartConfig.getLineConfig()`, `ChartConfig.getBarConfig()`, `ChartConfig.getDoughnutConfig()` for chart configurations
- Apply consistent tooltip styling using ChartConfig defaults

## Notes
- The chart-config.js file is already loaded in the HTML
- ChartConfig is available globally via window.ChartConfig
- All color values should come from the design system tokens

## Review

### Summary of Changes

1. **Updated Chart Configuration (chart-config.js)**:
   - Fixed CSS variable references to use actual HSL color values and hex codes
   - Updated color palettes to match the violet theme from CLAUDE.md
   - Set proper dark mode colors for text, backgrounds, and grid lines
   - Used the design system's 4px base unit for spacing

2. **Updated Dashboard Charts**:
   - Converted videos, clips, average views, and total views charts to use ChartConfig
   - Applied ChartConfig.getLineConfig() and ChartConfig.getDatasetStyle() functions
   - Used ChartConfig.createGradient() for gradient backgrounds

3. **Updated Color References**:
   - Replaced all `rgb(139, 92, 246)` with `ChartConfig.colors.chart.primary`
   - Replaced all `rgba(139, 92, 246, 0.1)` with appropriate gradient or rgba values
   - Updated demographic chart colors to use ChartConfig.colors.primary array
   - Updated sentiment chart to use ChartConfig.colors.status colors
   - Updated other hardcoded colors to use design system references

4. **Maintained Consistency**:
   - All charts now use the violet theme consistently
   - Tooltip styles use design system colors
   - Grid and axis colors match the dark theme aesthetic

### Key Benefits
- All chart colors now come from a centralized configuration
- Easy to update theme colors in one place (chart-config.js)
- Consistent use of the violet brand color across all visualizations
- Better maintainability and adherence to the design system