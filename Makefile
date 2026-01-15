# Makefile for Lyftr AI Assignment

.PHONY: up down logs test

# Start the services (detached mode, force build)
up:
	docker compose up -d --build

# Stop the services and remove volumes (clean slate)
down:
	docker compose down -v

# View logs for the api service
logs:
	docker compose logs -f api

# Run tests (executes the python script inside the container or locally)
# Note: The assignment implies running tests via a script, but we can map this 
# to our local test script or a test runner inside the container.
test:
	python test_request.py