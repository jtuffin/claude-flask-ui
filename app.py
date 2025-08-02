from flask import Flask, render_template, redirect, url_for
from flask_login import LoginManager, login_required, current_user
from models import db, User
from config import config
import os

def create_app(config_name=None):
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')
    
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Initialize extensions
    db.init_app(app)
    
    # Initialize login manager
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # Register blueprints
    from routes.auth import auth
    from routes.projects import projects
    from routes.claude import claude_bp
    
    app.register_blueprint(auth)
    app.register_blueprint(projects)
    app.register_blueprint(claude_bp)
    
    # Main routes
    @app.route('/')
    def index():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))
        return render_template('index.html')
    
    @app.route('/dashboard')
    @login_required
    def dashboard():
        from models import Project, ClaudeSession
        recent_projects = Project.query.filter_by(user_id=current_user.id).order_by(Project.updated_at.desc()).limit(5).all()
        recent_sessions = ClaudeSession.query.join(Project).filter(
            Project.user_id == current_user.id
        ).order_by(ClaudeSession.last_active.desc()).limit(5).all()
        
        return render_template('dashboard.html', 
                             recent_projects=recent_projects, 
                             recent_sessions=recent_sessions)
    
    # Create tables
    with app.app_context():
        db.create_all()
        
        # Create projects base directory if it doesn't exist
        projects_dir = app.config.get('PROJECTS_BASE_DIR')
        if projects_dir:
            os.makedirs(projects_dir, exist_ok=True)
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)