import os
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime, date


class SystemLogRepository:
    """
    Repository class for system log file operations.
    
    This repository handles reading and filtering log files from the logs directory.
    Logs are stored as JSON lines in daily log files.
    """
    
    def __init__(self):
        """
        Initialize SystemLogRepository with log directory path.
        """
        self.logs_dir = Path("logs")
        self.error_logs_dir = self.logs_dir / "error"
    
    def get_log_files_for_date(self, target_date: Optional[date] = None) -> List[Path]:
        """
        Get log file paths for a specific date.
        
        Args:
            target_date: Date to get log files for. If None, returns all log files.
            
        Returns:
            List[Path]: List of log file paths matching the date
        """
        if not self.error_logs_dir.exists():
            return []
        
        if target_date:
            log_file = self.error_logs_dir / f"error_{target_date.strftime('%Y-%m-%d')}.log"
            if log_file.exists():
                return [log_file]
            return []
        
        log_files = sorted(self.error_logs_dir.glob("error_*.log"), reverse=True)
        return log_files
    
    def read_log_file(self, log_file: Path) -> List[Dict[str, Any]]:
        """
        Read all log entries from a log file.
        
        Each line in the file is a JSON object representing a log entry.
        
        Args:
            log_file: Path to the log file
            
        Returns:
            List[Dict[str, Any]]: List of parsed log entries
        """
        log_entries = []
        
        if not log_file.exists():
            return log_entries
        
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue
                    
                    try:
                        log_entry = json.loads(line)
                        log_entry['_line_number'] = line_num
                        log_entry['_file_name'] = log_file.name
                        log_entries.append(log_entry)
                    except json.JSONDecodeError:
                        continue
        
        except Exception:
            pass
        
        return log_entries
    
    def get_all_logs_for_date(self, target_date: Optional[date] = None) -> List[Dict[str, Any]]:
        """
        Get all log entries for a specific date.
        
        Args:
            target_date: Date to get logs for. If None, gets logs from all files.
            
        Returns:
            List[Dict[str, Any]]: List of all log entries for the date
        """
        log_files = self.get_log_files_for_date(target_date)
        all_logs = []
        
        for log_file in log_files:
            logs = self.read_log_file(log_file)
            all_logs.extend(logs)
        
        return all_logs
    
    def filter_logs_by_date_range(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> List[Dict[str, Any]]:
        """
        Filter logs by date range based on log file names and entry timestamps.
        
        Args:
            start_date: Start date for filtering
            end_date: End date for filtering
            
        Returns:
            List[Dict[str, Any]]: Filtered log entries
        """
        all_logs = []
        
        if start_date and end_date:
            from datetime import timedelta
            current_date = start_date
            while current_date <= end_date:
                logs = self.get_all_logs_for_date(current_date)
                all_logs.extend(logs)
                current_date += timedelta(days=1)
        elif start_date:
            log_files = self.get_log_files_for_date(None)
            for log_file in log_files:
                file_date_str = log_file.stem.replace('error_', '')
                try:
                    file_date = datetime.strptime(file_date_str, '%Y-%m-%d').date()
                    if file_date >= start_date:
                        logs = self.read_log_file(log_file)
                        all_logs.extend(logs)
                except ValueError:
                    continue
        elif end_date:
            log_files = self.get_log_files_for_date(None)
            for log_file in log_files:
                file_date_str = log_file.stem.replace('error_', '')
                try:
                    file_date = datetime.strptime(file_date_str, '%Y-%m-%d').date()
                    if file_date <= end_date:
                        logs = self.read_log_file(log_file)
                        all_logs.extend(logs)
                except ValueError:
                    continue
        else:
            log_files = self.get_log_files_for_date(None)
            for log_file in log_files:
                logs = self.read_log_file(log_file)
                all_logs.extend(logs)
        
        if start_date or end_date:
            filtered_logs = []
            for log_entry in all_logs:
                timestamp_str = log_entry.get('timestamp', '')
                if timestamp_str:
                    try:
                        log_timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                        log_date = log_timestamp.date()
                        
                        if start_date and log_date < start_date:
                            continue
                        if end_date and log_date > end_date:
                            continue
                        
                        filtered_logs.append(log_entry)
                    except (ValueError, AttributeError):
                        continue
                else:
                    filtered_logs.append(log_entry)
            
            return filtered_logs
        
        return all_logs

