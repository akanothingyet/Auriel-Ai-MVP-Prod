@echo off
echo === Deploying Directus Extensions to Container ===
echo.

:: Create extensions directories in the container
echo Creating extension directories...
docker exec auriel-directus mkdir -p /directus/extensions/modules
docker exec auriel-directus mkdir -p /directus/extensions/interfaces

:: Deploy Visual Editor Config Module
echo Deploying Visual Editor Config Module...
docker cp "modules/visual-editor-config/index.js" auriel-directus:/directus/extensions/modules/
docker cp "modules/visual-editor-config/package.json" auriel-directus:/directus/extensions/modules/

:: Deploy Video Studio Dashboard Module
echo Deploying Video Studio Dashboard Module...
docker cp "modules/video-studio-dashboard/index.js" auriel-directus:/directus/extensions/modules/
docker cp "modules/video-studio-dashboard/package.json" auriel-directus:/directus/extensions/modules/

:: Deploy Visual Video Editor Interface
echo Deploying Visual Video Editor Interface...
docker cp "interfaces/visual-video-editor/index.js" auriel-directus:/directus/extensions/interfaces/
docker cp "interfaces/visual-video-editor/package.json" auriel-directus:/directus/extensions/interfaces/

:: Deploy Enhanced Video Preview Interface
echo Deploying Enhanced Video Preview Interface...
docker cp "interfaces/auriel-video-preview-enhanced/index.js" auriel-directus:/directus/extensions/interfaces/
docker cp "interfaces/auriel-video-preview-enhanced/package.json" auriel-directus:/directus/extensions/interfaces/

:: Set proper permissions
echo Setting permissions...
docker exec auriel-directus chown -R node:node /directus/extensions

:: Restart Directus to load extensions
echo Restarting Directus container to load extensions...
docker restart auriel-directus

echo.
echo === Deployment Complete ===
echo Extensions have been deployed to the Directus container.
echo The container is restarting to load the new extensions.
echo Wait 30 seconds, then check the Directus admin panel at http://localhost:8055