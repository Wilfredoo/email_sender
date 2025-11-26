.PHONY: run start stop clean

# Start the email sender
run:
	@echo "🚀 Starting Simple Email Sender..."
	@./venv/bin/python simple.py

# Same as run
start: run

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
	@echo "📧 Simple Email Sender Commands:"
	@echo ""
	@echo "  make run    - Start the email sender"
	@echo "  make start  - Same as run"
	@echo "  make stop   - Stop the email sender"
	@echo "  make clean  - Clean temporary files"
	@echo "  make install- Install dependencies"
	@echo "  make help   - Show this help"
	@echo ""
	@echo "After running 'make run', open: http://localhost:5000"