# Medical Receptionist AI Backend

This project is a real-world AI-powered backend solution for modern medical reception workflows. It connects a voice AI assistant to a FastAPI backend so incoming patient calls can be triaged automatically, summarized, and escalated to clinic staff through intelligent email notifications.

## Why this project matters

Healthcare reception teams often face a high volume of calls, urgent triage requests, and repetitive administrative tasks. This project demonstrates how AI can help reduce response delays, improve call handling, and ensure that urgent cases are routed quickly to the right people.

## What I built

- A FastAPI backend that receives real-time webhook events from Retell AI
- A voice-agent workflow that captures patient call context and extracts structured call details
- An urgency-based notification system that sends polished emails for emergency, urgent, or routine cases
- API endpoints for viewing recent calls and retrieving detailed call information
- Secure webhook handling with signature verification and environment-based configuration

## Core features

- Real-time webhook processing from Retell AI
- Automatic classification of call urgency
- Email notifications tailored for clinic staff
- Structured extraction of patient information such as name, DOB, callback number, insurance info, and reason for contact
- Background processing for fast and reliable webhook responses
- API documentation through FastAPI

## Tech stack

- Python
- FastAPI
- Uvicorn
- Pydantic
- Jinja2
- HTTPX
- Retell AI integration
- SMTP / SendGrid email delivery

## How it works

1. A patient call is handled by a voice AI assistant.
2. The assistant generates a structured summary of the conversation.
3. The backend receives the summary through a webhook and validates the request.
4. The system determines urgency and sends a formatted notification to clinic staff.

## Project highlights

This project showcases:

- End-to-end AI integration
- Backend API design and event-driven architecture
- Real-world healthcare workflow automation
- Secure handling of incoming webhook data
- Clear presentation of structured results for human operators

## Getting started

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Then update the environment file with your Retell and email configuration values, and start the server.

## Repository structure

- app/ — main FastAPI application and route handlers
- app/api/ — webhook and call management endpoints
- app/services/ — email and Retell AI integration logic
- app/models/ — structured data models for call summaries

## Why this is a strong portfolio project

This project demonstrates practical software engineering skills in a real-world domain: building a production-style backend, integrating third-party APIs, handling asynchronous events, securing webhooks, and creating a useful workflow that improves operational efficiency.

## Contact

If you would like to discuss this project further, I would be happy to share more details about the implementation and the technical decisions behind it.
