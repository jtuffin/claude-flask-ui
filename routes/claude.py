from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from flask_login import login_required, current_user
from models import db, Project, ClaudeSession, Message
from claude_client import ClaudeClient
from datetime import datetime
import uuid

claude_bp = Blueprint('claude', __name__)

@claude_bp.route('/projects/<int:project_id>/sessions/new', methods=['GET', 'POST'])
@login_required
def new_session(project_id):
    project = Project.query.filter_by(id=project_id, user_id=current_user.id).first_or_404()
    
    if request.method == 'POST':
        session_name = request.form.get('name', 'New Session')
        
        # Create new Claude session
        session_id = str(uuid.uuid4())
        claude_session = ClaudeSession(
            project_id=project.id,
            session_id=session_id,
            name=session_name
        )
        
        try:
            db.session.add(claude_session)
            db.session.commit()
            flash('Session created successfully!', 'success')
            return redirect(url_for('claude.view_session', session_id=claude_session.id))
        except Exception as e:
            db.session.rollback()
            flash('Failed to create session. Please try again.', 'error')
    
    return render_template('new_session.html', project=project)

@claude_bp.route('/sessions/<int:session_id>')
@login_required
def view_session(session_id):
    session = ClaudeSession.query.join(Project).filter(
        ClaudeSession.id == session_id,
        Project.user_id == current_user.id
    ).first_or_404()
    
    messages = Message.query.filter_by(session_id=session.id).order_by(Message.created_at.asc()).all()
    
    return render_template('session.html', session=session, messages=messages)

@claude_bp.route('/sessions/<int:session_id>/prompt', methods=['POST'])
@login_required
def send_prompt(session_id):
    session = ClaudeSession.query.join(Project).filter(
        ClaudeSession.id == session_id,
        Project.user_id == current_user.id
    ).first_or_404()
    
    prompt = request.form.get('prompt')
    if not prompt:
        flash('Prompt cannot be empty.', 'error')
        return redirect(url_for('claude.view_session', session_id=session_id))
    
    # Initialize Claude client
    claude_client = ClaudeClient(current_app.config.get('CLAUDE_CLI_PATH', 'claude'))
    
    # Execute prompt
    working_dir = session.project.get_full_path()
    response = claude_client.execute_prompt(prompt, working_dir)
    
    # Create message record
    message = Message(
        session_id=session.id,
        prompt=prompt,
        response=response.get('result', ''),
        cost_usd=response.get('total_cost_usd', 0.0),
        duration_ms=response.get('duration_ms', 0),
        is_error=response.get('is_error', False),
        model_name=response.get('model_name', 'Claude')
    )
    
    # Extract token usage if available
    usage = response.get('usage', {})
    message.input_tokens = usage.get('input_tokens', 0)
    message.output_tokens = usage.get('output_tokens', 0)
    message.tokens_used = message.input_tokens + message.output_tokens
    
    # Update session last active
    session.last_active = datetime.utcnow()
    
    try:
        db.session.add(message)
        db.session.commit()
        
        if response.get('is_error'):
            flash('Claude returned an error. Check the response below.', 'warning')
        else:
            flash('Prompt sent successfully!', 'success')
            
    except Exception as e:
        db.session.rollback()
        flash('Failed to save message. Please try again.', 'error')
    
    return redirect(url_for('claude.view_session', session_id=session_id))

# API endpoints
@claude_bp.route('/api/claude/prompt', methods=['POST'])
@login_required
def api_send_prompt():
    data = request.get_json()
    
    if not data or not data.get('prompt'):
        return jsonify({'error': 'Prompt is required'}), 400
    
    session_id = data.get('session_id')
    if not session_id:
        return jsonify({'error': 'Session ID is required'}), 400
    
    # Verify session belongs to user
    session = ClaudeSession.query.join(Project).filter(
        ClaudeSession.id == session_id,
        Project.user_id == current_user.id
    ).first()
    
    if not session:
        return jsonify({'error': 'Session not found'}), 404
    
    # Initialize Claude client
    claude_client = ClaudeClient(current_app.config.get('CLAUDE_CLI_PATH', 'claude'))
    
    # Execute prompt
    working_dir = session.project.get_full_path()
    response = claude_client.execute_prompt(data['prompt'], working_dir)
    
    # Create message record
    message = Message(
        session_id=session.id,
        prompt=data['prompt'],
        response=response.get('result', ''),
        cost_usd=response.get('total_cost_usd', 0.0),
        duration_ms=response.get('duration_ms', 0),
        is_error=response.get('is_error', False),
        model_name=response.get('model_name', 'Claude')
    )
    
    # Extract token usage if available
    usage = response.get('usage', {})
    message.input_tokens = usage.get('input_tokens', 0)
    message.output_tokens = usage.get('output_tokens', 0)
    message.tokens_used = message.input_tokens + message.output_tokens
    
    # Update session last active
    session.last_active = datetime.utcnow()
    
    try:
        db.session.add(message)
        db.session.commit()
        
        return jsonify({
            'id': message.id,
            'prompt': message.prompt,
            'response': message.response,
            'cost_usd': message.cost_usd,
            'tokens_used': message.tokens_used,
            'duration_ms': message.duration_ms,
            'is_error': message.is_error,
            'model_name': message.model_name,
            'created_at': message.created_at.isoformat()
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to save message'}), 500

@claude_bp.route('/api/sessions/<int:session_id>/messages')
@login_required
def api_get_messages(session_id):
    session = ClaudeSession.query.join(Project).filter(
        ClaudeSession.id == session_id,
        Project.user_id == current_user.id
    ).first()
    
    if not session:
        return jsonify({'error': 'Session not found'}), 404
    
    messages = Message.query.filter_by(session_id=session.id).order_by(Message.created_at.asc()).all()
    
    return jsonify([{
        'id': m.id,
        'prompt': m.prompt,
        'response': m.response,
        'cost_usd': m.cost_usd,
        'tokens_used': m.tokens_used,
        'duration_ms': m.duration_ms,
        'is_error': m.is_error,
        'model_name': m.model_name,
        'created_at': m.created_at.isoformat()
    } for m in messages])

@claude_bp.route('/api/claude/test')
@login_required
def api_test_claude():
    claude_client = ClaudeClient(current_app.config.get('CLAUDE_CLI_PATH', 'claude'))
    
    is_working = claude_client.test_connection()
    version = claude_client.get_version()
    
    return jsonify({
        'working': is_working,
        'version': version,
        'path': current_app.config.get('CLAUDE_CLI_PATH', 'claude')
    })