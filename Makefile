.PHONY: run start stop clean commercial simple

# Start the simple email sender
run:
	@echo "🚀 Starting Simple Email Sender..."
	@./venv/bin/python simple.py

# Start the simple email sender with personalization (no auth)
personal:
	@echo "🚀 Starting Simple Email Sender with Personalization..."
	@./venv/bin/python simple_personal.py

# Start the commercial version with authentication
commercial:
	@echo "🚀 Starting Commercial Email Sender with Authentication..."
	@./venv/bin/python commercial.py

# Same as run
start: run

# Run simple version
simple: run

# Stop any running python processes
stop:
	@echo "🛑 Stopping email sender..."
	@pkill -f "python.*simple.py" || true

# Clean up temporary files
clean:
	@echo "🧹 Cleaning up..."
	@find . -name "*.pyc" -delete
	@find . -name "__pycache__" -type d -exec rm -rf {} + || true

# Install dependencies
install:
	@echo "📦 Installing dependencies..."
	@./venv/bin/pip install -r requirements.txt

# Show help
help:
	@echo "📧 Email Sender Commands:"
	@echo ""
	@echo "  make simple     - Start the simple email sender (basic)"
	@echo "  make personal   - Start with personalization (no registration)"
	@echo "  make commercial - Start the commercial version (multi-user)"
	@echo "  make run        - Same as simple"
	@echo "  make start      - Same as simple"
	@echo "  make stop       - Stop the email sender"
	@echo "  make clean      - Clean temporary files"
	@echo "  make install    - Install dependencies"
	@echo "  make help       - Show this help"
	@echo ""
	@echo "After running, open: http://localhost:5000"