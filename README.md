# Claude Web Interface

A Flask-based web application for interfacing with Claude CLI, featuring project management, session tracking, and conversation history.

## Features

- **User Authentication**: Secure user registration and login system
- **Project Management**: Organize your work into projects with dedicated directories
- **Session Tracking**: Maintain conversation history across multiple Claude sessions
- **Claude CLI Integration**: Direct integration with `claude -p --output-format json`
- **Usage Analytics**: Track costs, token usage, and performance metrics
- **Responsive Design**: Modern, mobile-friendly Bootstrap interface

## Prerequisites

- Python 3.7+
- Claude CLI installed and accessible in PATH
- SQLite (included with Python)

## Installation

1. **Clone or copy the project files to your desired directory**

2. **Create a virtual environment (recommended)**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables** (optional):
   Create a `.env` file in the project root:
   ```env
   SECRET_KEY=your-secret-key-here
   FLASK_ENV=development
   CLAUDE_CLI_PATH=claude
   PROJECTS_BASE_DIR=~/claude-projects
   ```

5. **Initialize the database**:
   The database will be created automatically when you first run the application.

## Usage

1. **Start the application**:
   ```bash
   python app.py
   ```

2. **Open your browser** and navigate to `http://localhost:5000`

3. **Register a new account** or login if you already have one

4. **Create your first project**:
   - Click "New Project" 
   - Provide a name, description, and optional working directory
   - The working directory will be used as the context for Claude commands

5. **Start a Claude session**:
   - Open your project and click "New Session"
   - Give your session a descriptive name
   - Start chatting with Claude!

## Project Structure

```
claude-flask-ui/
├── app.py                 # Main Flask application
├── models.py             # Database models (User, Project, ClaudeSession, Message)
├── config.py             # Application configuration
├── claude_client.py      # Claude CLI integration
├── requirements.txt      # Python dependencies
├── routes/
│   ├── __init__.py
│   ├── auth.py           # Authentication routes
│   ├── projects.py       # Project management routes
│   └── claude.py         # Claude interaction routes
├── templates/
│   ├── base.html         # Base template
│   ├── index.html        # Home page
│   ├── dashboard.html    # User dashboard
│   ├── login.html        # Login page
│   ├── register.html     # Registration page
│   ├── projects.html     # Projects list
│   ├── project.html      # Project detail view
│   ├── new_project.html  # New project form
│   ├── edit_project.html # Edit project form
│   ├── session.html      # Claude session interface
│   └── new_session.html  # New session form
└── static/
    ├── css/
    │   └── style.css     # Custom styles
    └── js/
        └── app.js        # Frontend JavaScript
```

## API Endpoints

The application provides REST API endpoints for programmatic access:

### Projects
- `GET /api/projects` - List user projects
- `POST /api/projects` - Create new project

### Claude Integration
- `POST /api/claude/prompt` - Send prompt to Claude
- `GET /api/sessions/<id>/messages` - Get session messages
- `GET /api/claude/test` - Test Claude CLI connection

## Configuration Options

Environment variables you can set in `.env`:

- `SECRET_KEY` - Flask secret key for sessions (change in production!)
- `DATABASE_URL` - Database connection string (defaults to SQLite)
- `CLAUDE_CLI_PATH` - Path to Claude CLI executable (defaults to "claude")
- `PROJECTS_BASE_DIR` - Base directory for user projects (defaults to ~/claude-projects)
- `FLASK_ENV` - Flask environment (development/production)

## Database Schema

The application uses SQLite with the following tables:

- **Users**: User accounts with authentication
- **Projects**: User projects with optional working directories
- **ClaudeSessions**: Claude conversation sessions within projects
- **Messages**: Individual messages and responses with usage metrics

## Features in Detail

### Project Management
- Create projects with custom working directories
- Claude commands execute in project context
- Edit project settings and descriptions
- Delete projects (with confirmation)

### Session Management
- Multiple Claude sessions per project
- Persistent conversation history
- Cost and token usage tracking
- Response time monitoring

### Claude Integration
- Direct integration with Claude CLI JSON output
- Error handling and display
- Working directory context for commands
- Connection testing and diagnostics

## Security Considerations

- User passwords are hashed using Werkzeug's security functions
- Flask-Login handles session management
- CSRF protection with Flask-WTF
- Input validation and sanitization

## Development

To run in development mode:

```bash
export FLASK_ENV=development
python app.py
```

The application will run with debug mode enabled and auto-reload on file changes.

## Production Deployment

For production deployment:

1. Set `FLASK_ENV=production`
2. Use a proper WSGI server like Gunicorn
3. Set a strong `SECRET_KEY`
4. Consider using PostgreSQL instead of SQLite
5. Set up proper logging and monitoring

Example with Gunicorn:
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:create_app()
```

## Troubleshooting

### Claude CLI Not Found
- Ensure Claude CLI is installed and in your PATH
- Check the `CLAUDE_CLI_PATH` environment variable
- Use the "Test Claude CLI" button on the dashboard

### Database Issues
- Delete `claude_web.db` to reset the database
- Check file permissions in the application directory

### Permission Errors
- Ensure the application has write permissions for the database file
- Check permissions for the projects directory

## Contributing

Feel free to submit issues and enhancement requests!

## License

This project is provided as-is for educational and personal use.