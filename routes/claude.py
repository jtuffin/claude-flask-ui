from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app, Response, stream_template
from flask_login import login_required, current_user
from models import db, Project, ClaudeSession, Message
from claude_client import ClaudeClient
from datetime import datetime
import uuid
import json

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
    
    # Get skip permissions flag
    skip_permissions = request.form.get('skip_permissions', 'false').lower() == 'true'
    
    # Initialize Claude client
    claude_client = ClaudeClient(current_app.config.get('CLAUDE_CLI_PATH', 'claude'))
    
    # Execute prompt
    working_dir = session.project.get_full_path()
    response = claude_client.execute_prompt(prompt, working_dir, skip_permissions)
    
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

@claude_bp.route('/api/claude/stream', methods=['POST'])
@login_required
def api_stream_prompt():
    """Stream Claude response using Server-Sent Events"""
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
    
    # Capture application context and data outside generator to avoid detached instances
    app = current_app._get_current_object()
    claude_cli_path = current_app.config.get('CLAUDE_CLI_PATH', 'claude')
    working_dir = session.project.get_full_path()
    session_id_val = session.id
    prompt_text = data['prompt']
    skip_permissions = data.get('skip_permissions', False)
    
    def generate():
        """Generator function for SSE streaming"""
        with app.app_context():
            claude_client = ClaudeClient(claude_cli_path)
            
            # Re-fetch session object in new context to avoid detached instance
            session_obj = ClaudeSession.query.get(session_id_val)
            if not session_obj:
                yield f"data: {json.dumps({'type': 'error', 'error_message': 'Session not found'})}\n\n"
                return
            
            # Initialize message record
            message = None
            
            try:
                for chunk in claude_client.execute_prompt_streaming(prompt_text, working_dir, skip_permissions):
                    chunk_type = chunk.get('type')
                    
                    if chunk_type == 'init':
                        # Send initialization event
                        yield f"data: {json.dumps({'type': 'init', 'status': 'started'})}\n\n"
                    
                    elif chunk_type == 'content':
                        # Send content update
                        yield f"data: {json.dumps({'type': 'content', 'content': chunk.get('content', ''), 'model_name': chunk.get('model_name', 'Claude')})}\n\n"
                    
                    elif chunk_type == 'complete':
                        # Save message to database
                        message = Message(
                            session_id=session_obj.id,
                            prompt=prompt_text,
                            response=chunk.get('result', ''),
                            cost_usd=chunk.get('cost_usd', 0.0),
                            duration_ms=chunk.get('duration_ms', 0),
                            is_error=chunk.get('is_error', False),
                            model_name=chunk.get('model_name', 'Claude')
                        )
                        
                        # Extract token usage
                        usage = chunk.get('usage', {})
                        message.input_tokens = usage.get('input_tokens', 0)
                        message.output_tokens = usage.get('output_tokens', 0)
                        message.tokens_used = message.input_tokens + message.output_tokens
                        
                        # Update session last active
                        session_obj.last_active = datetime.utcnow()
                        
                        try:
                            db.session.add(message)
                            db.session.commit()
                            
                            # Send completion event with final data
                            completion_data = {
                                'type': 'complete',
                                'message_id': message.id,
                                'cost_usd': message.cost_usd,
                                'tokens_used': message.tokens_used,
                                'duration_ms': message.duration_ms,
                                'model_name': message.model_name,
                                'created_at': message.created_at.isoformat()
                            }
                            yield f"data: {json.dumps(completion_data)}\n\n"
                            
                        except Exception as e:
                            db.session.rollback()
                            error_data = {
                                'type': 'error',
                                'error_message': 'Failed to save message to database'
                            }
                            yield f"data: {json.dumps(error_data)}\n\n"
                    
                    elif chunk_type == 'error':
                        # Send error event
                        error_data = {
                            'type': 'error',
                            'error_message': chunk.get('error_message', 'Unknown error'),
                            'model_name': chunk.get('model_name', 'Claude')
                        }
                        yield f"data: {json.dumps(error_data)}\n\n"
                        
            except Exception as e:
                # Send final error event
                error_data = {
                    'type': 'error',
                    'error_message': f'Streaming error: {str(e)}'
                }
                yield f"data: {json.dumps(error_data)}\n\n"
    
    return Response(
        generate(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'Access-Control-Allow-Origin': '*'
        }
    )