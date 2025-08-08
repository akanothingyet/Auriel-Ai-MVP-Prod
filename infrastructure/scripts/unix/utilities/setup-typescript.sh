#!/bin/bash
# Setup script for Auriel AI Platform TypeScript client

echo "🚀 Setting up Auriel AI Platform TypeScript client..."
echo ""

# Install npm dependencies
echo "📦 Installing npm packages..."
npm install

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Make sure Docker services are running: docker compose up -d"
echo "2. Test the connection: npm run dev src/test-connection.ts"
echo "3. Build the TypeScript files: npm run build"
echo ""
echo "Example usage:"
echo "  - Check src/example-usage.ts for usage examples"
echo "  - Run: npm run dev src/example-usage.ts"
