import subprocess
import json
import os
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class ClaudeClient:
    def __init__(self, claude_cli_path: str = 'claude'):
        self.claude_cli_path = claude_cli_path
    
    def execute_prompt(self, prompt: str, working_directory: Optional[str] = None) -> Dict[str, Any]:
        """
        Execute a prompt using Claude CLI with JSON output
        
        Args:
            prompt: The prompt to send to Claude
            working_directory: Optional directory to run the command from
            
        Returns:
            Dictionary containing Claude's response and metadata
        """
        try:
            # Prepare the command
            cmd = [self.claude_cli_path, '-p', '--output-format', 'json']
            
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
                    'usage': {}
                }
            
            # Parse JSON response
            try:
                response = json.loads(stdout)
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
                    'usage': {}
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
                'usage': {}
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
                'usage': {}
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
                'usage': {}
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