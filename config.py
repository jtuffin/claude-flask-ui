import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///claude_web.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Claude CLI settings
    CLAUDE_CLI_PATH = os.environ.get('CLAUDE_CLI_PATH') or 'claude'
    
    # File upload settings
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    
    # User projects directory
    PROJECTS_BASE_DIR = os.environ.get('PROJECTS_BASE_DIR') or os.path.expanduser('~/claude-projects')
    
class DevelopmentConfig(Config):
    DEBUG = True

class ProductionConfig(Config):
    DEBUG = False

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}