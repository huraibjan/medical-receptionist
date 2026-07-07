#!/bin/bash

# Medical Receptionist Backend - Startup Script with ngrok
# This script starts both the FastAPI server and ngrok tunnel

set -e

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}  Medical Receptionist Backend - Retell AI Integration${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}\n"

# Check if .env file exists
if [ ! -f .env ]; then
    echo -e "${RED}❌ Error: .env file not found${NC}"
    echo -e "${YELLOW}Please create .env file from .env.example:${NC}"
    echo "cp .env.example .env"
    echo "Then edit .env with your credentials"
    exit 1
fi

# Check if virtual environment is activated
if [ -z "$VIRTUAL_ENV" ]; then
    echo -e "${YELLOW}⚠️  Virtual environment not activated${NC}"
    echo -e "${BLUE}Activating virtual environment...${NC}"
    source venv/bin/activate
fi

# Check if ngrok is installed
if ! command -v ngrok &> /dev/null; then
    echo -e "${RED}❌ Error: ngrok is not installed${NC}"
    echo -e "${YELLOW}Install ngrok:${NC}"
    echo "  macOS: brew install ngrok/ngrok/ngrok"
    echo "  Or download from: https://ngrok.com/download"
    exit 1
fi

# Check if ngrok is authenticated
if ! ngrok config check &> /dev/null; then
    echo -e "${YELLOW}⚠️  ngrok not authenticated${NC}"
    echo -e "${YELLOW}Run: ngrok config add-authtoken YOUR_TOKEN${NC}"
    echo "Get your token from: https://dashboard.ngrok.com/get-started/your-authtoken"
fi

echo -e "${GREEN}✓ Prerequisites checked${NC}\n"

# Start uvicorn server in background
echo -e "${BLUE}Starting FastAPI server...${NC}"
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
SERVER_PID=$!

# Wait for server to start
sleep 3

# Check if server started successfully
if ! ps -p $SERVER_PID > /dev/null; then
    echo -e "${RED}❌ Failed to start FastAPI server${NC}"
    exit 1
fi

echo -e "${GREEN}✓ FastAPI server running (PID: $SERVER_PID)${NC}"
echo -e "${BLUE}Local server: http://localhost:8000${NC}\n"

# Start ngrok tunnel
echo -e "${BLUE}Starting ngrok tunnel...${NC}"
ngrok http 8000 --log=stdout > /tmp/ngrok.log &
NGROK_PID=$!

# Wait for ngrok to start
sleep 3

# Get ngrok public URL
NGROK_URL=$(curl -s http://localhost:4040/api/tunnels | grep -o '"public_url":"https://[^"]*' | grep -o 'https://[^"]*' | head -1)

if [ -z "$NGROK_URL" ]; then
    echo -e "${RED}❌ Failed to get ngrok URL${NC}"
    echo -e "${YELLOW}Check ngrok logs: tail -f /tmp/ngrok.log${NC}"
    kill $SERVER_PID 2>/dev/null
    kill $NGROK_PID 2>/dev/null
    exit 1
fi

echo -e "${GREEN}✓ ngrok tunnel established${NC}\n"

echo -e "${GREEN}═══════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}  ✅ Server is running!${NC}"
echo -e "${GREEN}═══════════════════════════════════════════════════════${NC}\n"

echo -e "${BLUE}📍 Local URLs:${NC}"
echo -e "   API:      ${YELLOW}http://localhost:8000${NC}"
echo -e "   Docs:     ${YELLOW}http://localhost:8000/docs${NC}"
echo -e "   ngrok UI: ${YELLOW}http://localhost:4040${NC}\n"

echo -e "${BLUE}🌐 Public URLs (for Retell AI):${NC}"
echo -e "   Webhook:  ${GREEN}${NGROK_URL}/webhook${NC}"
echo -e "   API:      ${GREEN}${NGROK_URL}/api/calls${NC}\n"

echo -e "${YELLOW}📋 Next Steps:${NC}"
echo -e "   1. Copy the webhook URL: ${GREEN}${NGROK_URL}/webhook${NC}"
echo -e "   2. Go to Retell AI dashboard → Your Agent → Settings"
echo -e "   3. Paste the webhook URL"
echo -e "   4. Enable events: call_started, call_ended, call_analyzed"
echo -e "   5. Save configuration\n"

echo -e "${YELLOW}💡 Tips:${NC}"
echo -e "   • View ngrok requests: ${YELLOW}http://localhost:4040${NC}"
echo -e "   • API documentation: ${YELLOW}http://localhost:8000/docs${NC}"
echo -e "   • View logs in terminal"
echo -e "   • Press Ctrl+C to stop both servers\n"

echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}\n"

# Function to cleanup on exit
cleanup() {
    echo -e "\n${YELLOW}Shutting down...${NC}"
    kill $SERVER_PID 2>/dev/null
    kill $NGROK_PID 2>/dev/null
    echo -e "${GREEN}✓ Servers stopped${NC}"
    exit 0
}

# Trap Ctrl+C
trap cleanup INT TERM

# Wait for processes
wait
