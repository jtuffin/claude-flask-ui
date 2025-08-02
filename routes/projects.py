from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from flask_login import login_required, current_user
from models import db, Project, ClaudeSession
import os

projects = Blueprint('projects', __name__)

@projects.route('/projects')
@login_required
def list_projects():
    user_projects = Project.query.filter_by(user_id=current_user.id).order_by(Project.updated_at.desc()).all()
    return render_template('projects.html', projects=user_projects)

@projects.route('/projects/new', methods=['GET', 'POST'])
@login_required
def new_project():
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description', '')
        directory_path = request.form.get('directory_path', '')
        
        if not name:
            flash('Project name is required.', 'error')
            return render_template('new_project.html')
        
        # Create project directory if path provided
        if directory_path:
            full_path = os.path.expanduser(directory_path)
            try:
                os.makedirs(full_path, exist_ok=True)
            except Exception as e:
                flash(f'Could not create directory: {str(e)}', 'error')
                return render_template('new_project.html')
        
        project = Project(
            user_id=current_user.id,
            name=name,
            description=description,
            directory_path=directory_path
        )
        
        try:
            db.session.add(project)
            db.session.commit()
            flash('Project created successfully!', 'success')
            return redirect(url_for('projects.view_project', project_id=project.id))
        except Exception as e:
            db.session.rollback()
            flash('Failed to create project. Please try again.', 'error')
    
    return render_template('new_project.html')

@projects.route('/projects/<int:project_id>')
@login_required
def view_project(project_id):
    project = Project.query.filter_by(id=project_id, user_id=current_user.id).first_or_404()
    sessions = ClaudeSession.query.filter_by(project_id=project.id).order_by(ClaudeSession.last_active.desc()).all()
    return render_template('project.html', project=project, sessions=sessions)

@projects.route('/projects/<int:project_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_project(project_id):
    project = Project.query.filter_by(id=project_id, user_id=current_user.id).first_or_404()
    
    if request.method == 'POST':
        project.name = request.form.get('name', project.name)
        project.description = request.form.get('description', project.description)
        directory_path = request.form.get('directory_path', project.directory_path)
        
        # Update directory if changed
        if directory_path != project.directory_path:
            if directory_path:
                full_path = os.path.expanduser(directory_path)
                try:
                    os.makedirs(full_path, exist_ok=True)
                    project.directory_path = directory_path
                except Exception as e:
                    flash(f'Could not create directory: {str(e)}', 'error')
                    return render_template('edit_project.html', project=project)
            else:
                project.directory_path = None
        
        try:
            db.session.commit()
            flash('Project updated successfully!', 'success')
            return redirect(url_for('projects.view_project', project_id=project.id))
        except Exception as e:
            db.session.rollback()
            flash('Failed to update project. Please try again.', 'error')
    
    return render_template('edit_project.html', project=project)

@projects.route('/projects/<int:project_id>/delete', methods=['POST'])
@login_required
def delete_project(project_id):
    project = Project.query.filter_by(id=project_id, user_id=current_user.id).first_or_404()
    
    try:
        db.session.delete(project)
        db.session.commit()
        flash('Project deleted successfully.', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Failed to delete project.', 'error')
    
    return redirect(url_for('projects.list_projects'))

# API endpoints
@projects.route('/api/projects', methods=['GET'])
@login_required
def api_list_projects():
    user_projects = Project.query.filter_by(user_id=current_user.id).order_by(Project.updated_at.desc()).all()
    return jsonify([{
        'id': p.id,
        'name': p.name,
        'description': p.description,
        'directory_path': p.directory_path,
        'created_at': p.created_at.isoformat(),
        'updated_at': p.updated_at.isoformat()
    } for p in user_projects])

@projects.route('/api/projects', methods=['POST'])
@login_required
def api_create_project():
    data = request.get_json()
    
    if not data or not data.get('name'):
        return jsonify({'error': 'Project name is required'}), 400
    
    project = Project(
        user_id=current_user.id,
        name=data['name'],
        description=data.get('description', ''),
        directory_path=data.get('directory_path', '')
    )
    
    try:
        db.session.add(project)
        db.session.commit()
        return jsonify({
            'id': project.id,
            'name': project.name,
            'description': project.description,
            'directory_path': project.directory_path,
            'created_at': project.created_at.isoformat(),
            'updated_at': project.updated_at.isoformat()
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to create project'}), 500