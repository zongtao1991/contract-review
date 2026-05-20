"""线程安全的任务存储模块

功能：
1. 使用 threading.Lock 确保多线程安全
2. 支持任务的创建、更新、查询、删除
3. 支持任务历史记录
4. 支持统计数据
"""

import threading
import json
import os
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Dict, Optional, List, Any
from pathlib import Path

from models import TaskInfo, TaskStatus


PERSISTENCE_PATH = Path(__file__).parent / "task_storage.json"


@dataclass
class TaskRecord:
    """任务记录"""
    task_id: str
    filename: str
    status: TaskStatus
    progress: int
    message: str
    created_at: str
    updated_at: str
    result: Optional[Dict] = None
    error: Optional[str] = None
    file_size: int = 0
    use_ai: bool = True
    review_type: str = "standard"


class ThreadSafeTaskStorage:
    """线程安全的任务存储"""
    
    def __init__(self, persist: bool = True):
        self._lock = threading.Lock()
        self._tasks: Dict[str, TaskRecord] = {}
        self._history: List[TaskRecord] = []
        self._persist = persist
        self._max_history = 1000
        
        if self._persist:
            self._load_from_file()
    
    def _load_from_file(self):
        """从文件加载任务数据"""
        if PERSISTENCE_PATH.exists():
            try:
                with open(PERSISTENCE_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    
                    for task_data in data.get("tasks", []):
                        task = TaskRecord(
                            task_id=task_data["task_id"],
                            filename=task_data.get("filename", "unknown"),
                            status=TaskStatus(task_data.get("status", "pending")),
                            progress=task_data.get("progress", 0),
                            message=task_data.get("message", ""),
                            created_at=task_data.get("created_at", datetime.now().isoformat()),
                            updated_at=task_data.get("updated_at", datetime.now().isoformat()),
                            result=task_data.get("result"),
                            error=task_data.get("error"),
                            file_size=task_data.get("file_size", 0),
                            use_ai=task_data.get("use_ai", True),
                            review_type=task_data.get("review_type", "standard")
                        )
                        self._tasks[task.task_id] = task
                    
                    for hist_data in data.get("history", []):
                        hist = TaskRecord(
                            task_id=hist_data["task_id"],
                            filename=hist_data.get("filename", "unknown"),
                            status=TaskStatus(hist_data.get("status", "completed")),
                            progress=hist_data.get("progress", 100),
                            message=hist_data.get("message", ""),
                            created_at=hist_data.get("created_at", datetime.now().isoformat()),
                            updated_at=hist_data.get("updated_at", datetime.now().isoformat()),
                            result=hist_data.get("result"),
                            error=hist_data.get("error"),
                            file_size=hist_data.get("file_size", 0),
                            use_ai=hist_data.get("use_ai", True),
                            review_type=hist_data.get("review_type", "standard")
                        )
                        self._history.append(hist)
                    
            except Exception:
                pass
    
    def _save_to_file(self):
        """保存任务数据到文件"""
        if not self._persist:
            return
        
        try:
            data = {
                "tasks": [],
                "history": []
            }
            
            for task in self._tasks.values():
                task_dict = asdict(task)
                task_dict["status"] = task.status.value
                data["tasks"].append(task_dict)
            
            for hist in self._history[-self._max_history:]:
                hist_dict = asdict(hist)
                hist_dict["status"] = hist.status.value
                data["history"].append(hist_dict)
            
            with open(PERSISTENCE_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2, default=str)
                
        except Exception:
            pass
    
    def create_task(self, task_id: str, filename: str, file_size: int = 0,
                   use_ai: bool = True, review_type: str = "standard") -> TaskRecord:
        """创建新任务"""
        with self._lock:
            now = datetime.now().isoformat()
            task = TaskRecord(
                task_id=task_id,
                filename=filename,
                status=TaskStatus.PENDING,
                progress=0,
                message="任务已创建，等待处理",
                created_at=now,
                updated_at=now,
                file_size=file_size,
                use_ai=use_ai,
                review_type=review_type
            )
            self._tasks[task_id] = task
            self._save_to_file()
            return task
    
    def get_task(self, task_id: str) -> Optional[TaskRecord]:
        """获取任务"""
        with self._lock:
            return self._tasks.get(task_id)
    
    def update_task(self, task_id: str, status: Optional[TaskStatus] = None,
                    progress: Optional[int] = None, message: Optional[str] = None,
                    result: Optional[Dict] = None, error: Optional[str] = None) -> bool:
        """更新任务状态"""
        with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return False
            
            if status is not None:
                task.status = status
            if progress is not None:
                task.progress = max(0, min(100, progress))
            if message is not None:
                task.message = message
            if result is not None:
                task.result = result
            if error is not None:
                task.error = error
            
            task.updated_at = datetime.now().isoformat()
            
            if status in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
                self._move_to_history(task_id)
            
            self._save_to_file()
            return True
    
    def _move_to_history(self, task_id: str):
        """将任务移动到历史记录"""
        task = self._tasks.pop(task_id, None)
        if task:
            self._history.append(task)
            if len(self._history) > self._max_history:
                self._history = self._history[-self._max_history:]
    
    def delete_task(self, task_id: str) -> bool:
        """删除任务"""
        with self._lock:
            if task_id in self._tasks:
                del self._tasks[task_id]
                self._save_to_file()
                return True
            return False
    
    def get_all_active_tasks(self) -> List[TaskRecord]:
        """获取所有活跃任务"""
        with self._lock:
            return list(self._tasks.values())
    
    def get_history(self, limit: int = 100, offset: int = 0) -> List[TaskRecord]:
        """获取历史任务"""
        with self._lock:
            history = self._history[::-1]
            return history[offset:offset + limit]
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取统计数据"""
        with self._lock:
            total = len(self._history)
            completed = sum(1 for t in self._history if t.status == TaskStatus.COMPLETED)
            failed = sum(1 for t in self._history if t.status == TaskStatus.FAILED)
            pending = len(self._tasks)
            
            high_risk_total = 0
            total_files = 0
            
            for task in self._history:
                if task.result and "summary" in task.result:
                    summary = task.result["summary"]
                    high_risk_total += summary.get("high", 0)
                    total_files += 1
            
            avg_risk = 0
            if total_files > 0:
                avg_risk = high_risk_total / total_files
            
            return {
                "total_tasks": total,
                "active_tasks": pending,
                "completed_tasks": completed,
                "failed_tasks": failed,
                "average_high_risk_per_file": round(avg_risk, 2),
                "total_history_records": len(self._history),
                "max_history": self._max_history
            }
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """获取仪表盘数据"""
        stats = self.get_statistics()
        
        recent_tasks = []
        for task in reversed(self._history[-20:]):
            summary = task.result.get("summary", {}) if task.result else {}
            recent_tasks.append({
                "task_id": task.task_id,
                "filename": task.filename,
                "status": task.status.value,
                "progress": task.progress,
                "message": task.message,
                "created_at": task.created_at,
                "updated_at": task.updated_at,
                "high_risk": summary.get("high", 0),
                "medium_risk": summary.get("medium", 0),
                "compliance_index": summary.get("compliance_index", 100),
                "error": task.error
            })
        
        active = []
        for task in self.get_all_active_tasks():
            active.append({
                "task_id": task.task_id,
                "filename": task.filename,
                "status": task.status.value,
                "progress": task.progress,
                "message": task.message,
                "created_at": task.created_at,
                "file_size": task.file_size,
                "use_ai": task.use_ai
            })
        
        return {
            "statistics": stats,
            "recent_tasks": recent_tasks,
            "active_tasks": active
        }


_task_storage: Optional[ThreadSafeTaskStorage] = None


def get_task_storage() -> ThreadSafeTaskStorage:
    """获取线程安全的任务存储单例"""
    global _task_storage
    if _task_storage is None:
        _task_storage = ThreadSafeTaskStorage()
    return _task_storage
