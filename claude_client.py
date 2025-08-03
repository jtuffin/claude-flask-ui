import subprocess
import json
import os
import logging
import re
from typing import Dict, Any, Optional, Generator, Tuple
import threading
import queue

logger = logging.getLogger(__name__)

class ClaudeClient:
    def __init__(self, claude_cli_path: str = 'claude'):
        self.claude_cli_path = claude_cli_path
    
    def _extract_model_info(self, response_text: str) -> str:
        """
        Extract model information from Claude's response text
        
        Args:
            response_text: The response text from Claude
            
        Returns:
            Model name or default
        """
        if not response_text:
            return 'Claude'
            
        # Try to extract model from common patterns
        model_patterns = [
            r'Claude Code[,\s]*powered by ([^(]+)',
            r'model ID:\s*([^)]+)',
            r'I\'m ([^,]+)',
            r'Sonnet 4',
            r'Claude[- ]?(?:Sonnet|Haiku|Opus).*?(?:3\.5|4)',
        ]
        
        for pattern in model_patterns:
            match = re.search(pattern, response_text, re.IGNORECASE)
            if match:
                model_name = match.group(1) if len(match.groups()) > 0 else match.group(0)
                # Clean up the model name
                model_name = model_name.strip().replace('claude-', 'Claude ').title()
                if 'Sonnet' in model_name and '4' in model_name:
                    return 'Claude Sonnet 4'
                elif 'Sonnet' in model_name:
                    return 'Claude Sonnet'
                return model_name
        
        # Default fallback - try to detect from response characteristics
        if len(response_text) > 1000:  # Long responses typically from larger models
            return 'Claude Sonnet'
        
        return 'Claude'
    
    def execute_prompt_streaming(self, prompt: str, working_directory: Optional[str] = None, skip_permissions: bool = False) -> Generator[Dict[str, Any], None, None]:
        """
        Execute a prompt using Claude CLI with streaming JSON output
        
        Args:
            prompt: The prompt to send to Claude
            working_directory: Optional directory to run the command from
            skip_permissions: Whether to skip permission checks
            
        Yields:
            Dictionary containing streaming Claude responses and metadata
        """
        try:
            # Prepare the command for streaming
            cmd = [self.claude_cli_path, '-p', '--output-format', 'stream-json', '--verbose']
            
            if skip_permissions:
                cmd.append('--dangerously-skip-permissions')
            
            # Set working directory if provided
            env = os.environ.copy()
            cwd = working_directory if working_directory else None
            
            # Execute the command
            process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                cwd=cwd,
                env=env,
                bufsize=1,  # Line buffered
                universal_newlines=True
            )
            
            # Send the prompt
            process.stdin.write(prompt)
            process.stdin.close()
            
            # Variables to track state
            full_response = ""
            session_id = None
            model_name = "Claude"
            total_cost = 0.0
            usage_info = {}
            duration_ms = 0
            
            # Read streaming output line by line
            for line in process.stdout:
                line = line.strip()
                if not line:
                    continue
                
                try:
                    data = json.loads(line)
                    
                    if data.get('type') == 'system' and data.get('subtype') == 'init':
                        # System initialization
                        session_id = data.get('session_id')
                        yield {
                            'type': 'init',
                            'session_id': session_id,
                            'status': 'started'
                        }
                    
                    elif data.get('type') == 'assistant':
                        # Assistant message chunk
                        message = data.get('message', {})
                        content = message.get('content', [])
                        
                        if content and len(content) > 0 and content[0].get('type') == 'text':
                            chunk_text = content[0].get('text', '')
                            full_response = chunk_text  # Stream-json gives full text, not incremental
                            
                            # Extract model name
                            if message.get('model'):
                                model_name = self._format_model_name(message['model'])
                            
                            yield {
                                'type': 'content',
                                'content': chunk_text,
                                'full_response': full_response,
                                'model_name': model_name
                            }
                    
                    elif data.get('type') == 'result':
                        # Final result
                        total_cost = data.get('total_cost_usd', 0.0)
                        usage_info = data.get('usage', {})
                        duration_ms = data.get('duration_ms', 0)
                        
                        yield {
                            'type': 'complete',
                            'result': data.get('result', full_response),
                            'cost_usd': total_cost,
                            'duration_ms': duration_ms,
                            'usage': usage_info,
                            'model_name': model_name,
                            'session_id': session_id,
                            'is_error': data.get('is_error', False)
                        }
                        
                except json.JSONDecodeError as e:
                    logger.warning(f"Failed to parse streaming JSON line: {line[:100]}... Error: {e}")
                    continue
            
            # Wait for process to complete
            return_code = process.wait()
            
            if return_code != 0:
                stderr_output = process.stderr.read()
                logger.error(f"Claude CLI streaming error: {stderr_output}")
                yield {
                    'type': 'error',
                    'error_message': stderr_output,
                    'is_error': True,
                    'model_name': model_name
                }
                
        except Exception as e:
            logger.error(f"Unexpected error in streaming execution: {str(e)}")
            yield {
                'type': 'error',
                'error_message': f"Unexpected error: {str(e)}",
                'is_error': True,
                'model_name': 'Claude'
            }
    
    def _format_model_name(self, model_id: str) -> str:
        """Format model ID into a readable name"""
        if 'claude-sonnet-4' in model_id:
            return 'Claude Sonnet 4'
        elif 'claude-sonnet' in model_id:
            return 'Claude Sonnet'
        elif 'claude-haiku' in model_id:
            return 'Claude Haiku'
        elif 'claude-opus' in model_id:
            return 'Claude Opus'
        else:
            return 'Claude'
    
    def execute_prompt(self, prompt: str, working_directory: Optional[str] = None, skip_permissions: bool = False) -> Dict[str, Any]:
        """
        Execute a prompt using Claude CLI with JSON output
        
        Args:
            prompt: The prompt to send to Claude
            working_directory: Optional directory to run the command from
            skip_permissions: Whether to skip permission checks
            
        Returns:
            Dictionary containing Claude's response and metadata
        """
        try:
            # Prepare the command
            cmd = [self.claude_cli_path, '-p', '--output-format', 'json']
            
            if skip_permissions:
                cmd.append('--dangerously-skip-permissions')
            
            # Set working directory if provided
            env = os.environ.copy()
            cwd = working_directory if working_directory else None
            
            # Execute the command
            process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                cwd=cwd,
                env=env
            )
            
            stdout, stderr = process.communicate(input=prompt)
            
            if process.returncode != 0:
                logger.error(f"Claude CLI error: {stderr}")
                return {
                    'type': 'error',
                    'is_error': True,
                    'error_message': stderr,
                    'result': None,
                    'duration_ms': 0,
                    'total_cost_usd': 0.0,
                    'usage': {},
                    'model_name': 'Claude'
                }
            
            # Parse JSON response
            try:
                response = json.loads(stdout)
                # Add model information to response
                if 'result' in response and response['result']:
                    response['model_name'] = self._extract_model_info(response['result'])
                else:
                    response['model_name'] = 'Claude'
                return response
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse Claude CLI JSON response: {e}")
                return {
                    'type': 'error',
                    'is_error': True,
                    'error_message': f"Invalid JSON response: {str(e)}",
                    'result': stdout,  # Return raw output for debugging
                    'duration_ms': 0,
                    'total_cost_usd': 0.0,
                    'usage': {},
                    'model_name': 'Claude'
                }
                
        except subprocess.TimeoutExpired:
            logger.error("Claude CLI command timed out")
            return {
                'type': 'error',
                'is_error': True,
                'error_message': "Command timed out",
                'result': None,
                'duration_ms': 0,
                'total_cost_usd': 0.0,
                'usage': {},
                'model_name': 'Claude'
            }
        except FileNotFoundError:
            logger.error(f"Claude CLI not found at path: {self.claude_cli_path}")
            return {
                'type': 'error',
                'is_error': True,
                'error_message': f"Claude CLI not found at path: {self.claude_cli_path}",
                'result': None,
                'duration_ms': 0,
                'total_cost_usd': 0.0,
                'usage': {},
                'model_name': 'Claude'
            }
        except Exception as e:
            logger.error(f"Unexpected error running Claude CLI: {str(e)}")
            return {
                'type': 'error',
                'is_error': True,
                'error_message': f"Unexpected error: {str(e)}",
                'result': None,
                'duration_ms': 0,
                'total_cost_usd': 0.0,
                'usage': {},
                'model_name': 'Claude'
            }
    
    def test_connection(self) -> bool:
        """
        Test if Claude CLI is available and working
        
        Returns:
            True if Claude CLI is working, False otherwise
        """
        try:
            result = subprocess.run(
                [self.claude_cli_path, '--version'],
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
            return False
    
    def get_version(self) -> Optional[str]:
        """
        Get Claude CLI version
        
        Returns:
            Version string or None if not available
        """
        try:
            result = subprocess.run(
                [self.claude_cli_path, '--version'],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                return result.stdout.strip()
            return None
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
            return None