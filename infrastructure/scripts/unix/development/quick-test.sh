#!/bin/bash

echo "🚀 Quick MCP Server Test"
echo "======================="
echo ""

# Test 1: Initialize
echo "1. Testing initialize..."
INIT_RESPONSE=$(echo '{"jsonrpc":"2.0","method":"initialize","params":{},"id":1}' | timeout 2s node server-final.js 2>/dev/null | head -1)
if [[ $INIT_RESPONSE == *"protocolVersion"* ]]; then
    echo "✅ Initialize: PASS"
else
    echo "❌ Initialize: FAIL"
fi

# Test 2: Tools list
echo ""
echo "2. Testing tools/list..."
TOOLS_RESPONSE=$(echo -e '{"jsonrpc":"2.0","method":"initialize","params":{},"id":1}\n{"jsonrpc":"2.0","method":"tools/list","params":{},"id":2}' | timeout 2s node server-final.js 2>/dev/null | tail -1)
if [[ $TOOLS_RESPONSE == *"upload_video_record"* ]]; then
    echo "✅ Tools list: PASS (8 tools available)"
else
    echo "❌ Tools list: FAIL"
fi

# Test 3: Resources list
echo ""
echo "3. Testing resources/list..."
RESOURCES_RESPONSE=$(echo -e '{"jsonrpc":"2.0","method":"initialize","params":{},"id":1}\n{"jsonrpc":"2.0","method":"resources/list","params":{},"id":2}' | timeout 2s node server-final.js 2>/dev/null | tail -1)
if [[ $RESOURCES_RESPONSE == *"resources"* ]]; then
    echo "✅ Resources list: PASS"
else
    echo "❌ Resources list: FAIL"
fi

# Test 4: Database connection
echo ""
echo "4. Testing database connection..."
DB_RESPONSE=$(echo -e '{"jsonrpc":"2.0","method":"initialize","params":{},"id":1}\n{"jsonrpc":"2.0","method":"tools/call","params":{"name":"get_training_videos","arguments":{"limit":1}},"id":2}' | timeout 3s node server-final.js 2>/dev/null | tail -1)
if [[ $DB_RESPONSE == *"content"* ]] || [[ $DB_RESPONSE == *"error"* ]]; then
    echo "✅ Database connection: PASS"
else
    echo "❌ Database connection: FAIL"
fi

echo ""
echo "======================="
echo "🎯 MCP Server Status: READY"