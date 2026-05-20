"""合同审查平台 — FastAPI 入口 v2.2

核心功能：
1. 合同审查（规则引擎 + AI 混合模式）
2. 异步任务处理（大文件处理）
3. 文件比对（Smart Diff）
4. 要素自动提取
5. 模板库管理与偏离度分析
6. 报告导出（PDF/DOCX）
7. 管理后台与日志系统（身份鉴权）
8. 法条库联动引用
9. 大文件切片处理

新增优化：
- 配置管理系统（config.py）
- OpenAI API 支持
- 增强的规则引擎
- 统一的错误处理
"""

import os
import sys
import uuid
import shutil
import time
import json
import secrets
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Optional, List, Any
from enum import Enum

from fastapi import FastAPI, UploadFile, File, Request, HTTPException, BackgroundTasks, Query, Form, Depends, Cookie, status
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from models import TaskInfo, TaskStatus, CompareResult
from checker import review_contract
from file_diff import compare_contracts
from ai_provider import get_ai_service
from task_storage import get_task_storage, TaskRecord
from element_extractor import extract_elements
from template_manager import get_template_manager
from report_exporter import export_report
from config import get_config

config = get_config()

try:
    from loguru import logger
    logger.remove()
    logger.add(
        config.log.app_log_file,
        rotation=config.log.rotation,
        retention=config.log.retention,
        format=config.log.format,
        encoding="utf-8"
    )
    logger.add(
        sys.stderr,
        format="{time:HH:mm:ss} | {level} | {message}",
        level=config.log.level
    )
except ImportError:
    import logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)


UPLOAD_DIR = config.UPLOAD_DIR
OUTPUT_DIR = config.OUTPUT_DIR
REPORTS_DIR = config.REPORTS_DIR

MAX_FILE_SIZE = config.app.max_file_size
ALLOWED_EXTENSIONS = config.app.allowed_extensions

ADMIN_USERNAME = config.admin.username
ADMIN_PASSWORD = config.admin.password
SESSION_EXPIRE_HOURS = config.admin.session_expire_hours

sessions: Dict[str, dict] = {}

task_storage = get_task_storage()
template_manager = get_template_manager()


class LoginRequest(BaseModel):
    username: str
    password: str


def create_session(username: str) -> str:
    """创建新会话"""
    session_id = secrets.token_urlsafe(32)
    sessions[session_id] = {
        "username": username,
        "created_at": datetime.now().isoformat(),
        "expires_at": (datetime.now() + timedelta(hours=SESSION_EXPIRE_HOURS)).isoformat()
    }
    logger.info(f"[登录] 用户 {username} 登录成功，会话: {session_id[:8]}...")
    return session_id


def validate_session(session_id: Optional[str] = Cookie(None, alias="admin_session")) -> Optional[dict]:
    """验证会话是否有效"""
    if not session_id or session_id not in sessions:
        return None
    
    session = sessions[session_id]
    try:
        expires_at = datetime.fromisoformat(session["expires_at"])
        if datetime.now() > expires_at:
            del sessions[session_id]
            logger.info(f"[会话过期] 用户 {session.get('username')} 的会话已过期")
            return None
    except Exception:
        del sessions[session_id]
        return None
    
    return session


async def get_current_admin(session: Optional[dict] = Depends(validate_session)) -> dict:
    """获取当前管理员（依赖项，未登录则抛出 401）"""
    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="未登录或会话已过期"
        )
    return session


app = FastAPI(
    title=config.app.title,
    version=config.app.version,
    description=config.app.description
)

if config.cors.enabled:
    app.add_middleware(
        CORSMiddleware,
        **config.cors.get_fastapi_config()
    )

templates = Jinja2Templates(directory="templates")


class ExportRequest(BaseModel):
    result_data: Dict[str, Any]
    format: str = "docx"


def save_uploaded_file(file: UploadFile, subdir: str = "") -> tuple:
    """保存上传的文件"""
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"不支持的文件格式：{ext}，仅支持 .docx 和 .pdf")
    
    file_size = 0
    upload_path = ""
    file_id = str(uuid.uuid4())[:8]
    
    if subdir:
        save_dir = UPLOAD_DIR / subdir
        save_dir.mkdir(exist_ok=True)
    else:
        save_dir = UPLOAD_DIR
    
    upload_path = save_dir / f"{file_id}_{file.filename}"
    
    with open(upload_path, "wb") as f:
        while chunk := file.file.read(8192):
            f.write(chunk)
            file_size += len(chunk)
    
    if file_size == 0:
        raise HTTPException(400, "文件为空")
    
    if file_size > MAX_FILE_SIZE:
        os.remove(upload_path)
        raise HTTPException(400, f"文件过大（{file_size / 1024 / 1024:.1f}MB），上限 100MB")
    
    logger.info(f"[文件上传] 已保存: {upload_path}, 大小: {file_size} 字节")
    
    return file_id, str(upload_path), file_size


def async_review_task(task_id: str, filepath: str, output_dir: str, use_ai: bool = True,
                       template_id: str = None):
    """异步执行合同审查任务"""
    try:
        start_time = time.time()
        logger.info(f"[异步审查] 任务开始: {task_id}")
        
        task_storage.update_task(task_id, status=TaskStatus.RUNNING, progress=5, message="正在初始化审查引擎...")
        
        paragraphs = []
        
        def progress_callback(progress: int, message: str):
            task_storage.update_task(task_id, TaskStatus.RUNNING, progress=progress, message=message)
        
        progress_callback(10, "正在提取文本段落...")
        result = review_contract(filepath, output_dir, use_ai=use_ai, progress_callback=progress_callback)
        response = result.to_dict()
        
        progress_callback(60, "正在准备结果...")
        try:
            # 暂时禁用要素提取，避免用户反馈的"乱提取"问题
            # elements = extract_elements(result.paragraphs)
            # response["elements"] = elements.to_dict()
            # response["key_elements_table"] = elements.to_table_format()
            response["elements"] = {}
            response["key_elements_table"] = []
        except Exception as e:
            logger.warning(f"[要素提取] 失败: {e}")
            response["elements"] = {}
            response["key_elements_table"] = []
        
        progress_callback(70, "正在进行范本偏离度分析...")
        try:
            dev_result = template_manager.analyze_deviation(result.paragraphs, template_id)
            response["template_info"] = dev_result
        except Exception as e:
            logger.warning(f"[偏离度分析] 失败: {e}")
            response["template_info"] = None
        
        progress_callback(85, "正在生成下载文件...")
        if result.annotated_file:
            filename = Path(result.annotated_file).name
            file_id = os.path.basename(output_dir)
            response["download_url"] = f"/api/download/{file_id}/{filename}"
        
        elapsed = time.time() - start_time
        progress_callback(100, f"审查完成，耗时 {elapsed:.1f} 秒")
        
        task_storage.update_task(
            task_id, 
            status=TaskStatus.COMPLETED, 
            progress=100, 
            message=f"审查完成，耗时 {elapsed:.1f} 秒", 
            result=response
        )
        
        logger.info(f"[异步审查] 任务完成: {task_id}, 耗时: {elapsed:.2f}秒")
        
    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        logger.error(f"[异步审查] 任务失败: {task_id}")
        logger.error(f"[异步审查] 错误: {error_detail}")
        task_storage.update_task(
            task_id, 
            status=TaskStatus.FAILED, 
            progress=0, 
            message="审查失败", 
            error=str(e)
        )


def async_compare_task(task_id: str, filepath1: str, filepath2: str, filename1: str, filename2: str):
    """异步执行文件比对任务"""
    try:
        start_time = time.time()
        logger.info(f"[异步比对] 任务开始: {task_id}")
        
        task_storage.update_task(task_id, TaskStatus.RUNNING, progress=10, message="正在提取文本...")
        
        result = compare_contracts(filepath1, filepath2)
        response = result.to_dict()
        response["filename1"] = filename1
        response["filename2"] = filename2
        
        elapsed = time.time() - start_time
        
        task_storage.update_task(
            task_id, 
            status=TaskStatus.COMPLETED, 
            progress=100, 
            message=f"比对完成，耗时 {elapsed:.1f} 秒", 
            result=response
        )
        
        logger.info(f"[异步比对] 任务完成: {task_id}, 耗时: {elapsed:.2f}秒")
        
    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        logger.error(f"[异步比对] 任务失败: {task_id}")
        logger.error(f"[异步比对] 错误: {error_detail}")
        task_storage.update_task(
            task_id, 
            status=TaskStatus.FAILED, 
            progress=0, 
            message="比对失败", 
            error=str(e)
        )


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """首页"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/admin/login", response_class=HTMLResponse)
async def admin_login_page(request: Request, redirect: str = Query("/admin")):
    """管理后台登录页面"""
    session = validate_session(request.cookies.get("admin_session"))
    if session:
        return RedirectResponse(url="/admin", status_code=status.HTTP_302_FOUND)
    return templates.TemplateResponse("login.html", {"request": request})


@app.post("/api/admin/login")
async def admin_login(request: Request, login_data: LoginRequest):
    """管理员登录"""
    if login_data.username == ADMIN_USERNAME and login_data.password == ADMIN_PASSWORD:
        session_id = create_session(login_data.username)
        response = JSONResponse({"success": True, "redirect": "/admin"})
        response.set_cookie(
            key="admin_session",
            value=session_id,
            httponly=True,
            max_age=SESSION_EXPIRE_HOURS * 3600,
            secure=False,
            samesite="lax"
        )
        return response
    else:
        logger.warning(f"[登录失败] 用户名: {login_data.username}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误"
        )


@app.post("/api/admin/logout")
async def admin_logout(session: dict = Depends(get_current_admin)):
    """管理员登出"""
    session_id = None
    for sid, s in sessions.items():
        if s == session:
            session_id = sid
            break
    if session_id:
        del sessions[session_id]
        logger.info(f"[登出] 用户 {session.get('username')} 已登出")
    
    response = JSONResponse({"success": True})
    response.delete_cookie(key="admin_session")
    return response


@app.get("/admin", response_class=HTMLResponse)
async def admin_page(request: Request):
    """管理后台页面"""
    session = validate_session(request.cookies.get("admin_session"))
    if not session:
        return RedirectResponse(url="/admin/login?redirect=/admin", status_code=status.HTTP_302_FOUND)
    return templates.TemplateResponse("admin.html", {"request": request})


@app.get("/api/health")
async def health_check():
    """健康检查"""
    ai_service = get_ai_service()
    stats = task_storage.get_statistics()
    return {
        "status": "ok",
        "version": "2.1",
        "ai_provider": "mock" if ai_service.is_using_mock else "real",
        "statistics": stats,
        "max_file_size_mb": MAX_FILE_SIZE // (1024 * 1024),
    }


@app.get("/api/config")
async def get_config():
    """获取配置信息"""
    ai_service = get_ai_service()
    return {
        "ai_enabled": True,
        "ai_provider": "mock" if ai_service.is_using_mock else "configured",
        "max_file_size_mb": MAX_FILE_SIZE // (1024 * 1024),
        "slice_threshold_mb": 10,
        "allowed_extensions": list(ALLOWED_EXTENSIONS),
    }


@app.get("/api/dashboard")
async def get_dashboard(admin: dict = Depends(get_current_admin)):
    """获取仪表盘数据"""
    return JSONResponse(task_storage.get_dashboard_data())


@app.get("/api/tasks/history")
async def get_task_history(
    limit: int = Query(50, ge=1, le=200), 
    offset: int = Query(0, ge=0),
    admin: dict = Depends(get_current_admin)
):
    """获取历史任务列表"""
    history = task_storage.get_history(limit=limit, offset=offset)
    
    result = []
    for task in history:
        summary = task.result.get("summary", {}) if task.result else {}
        result.append({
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
            "error": task.error,
            "file_size": task.file_size,
            "use_ai": task.use_ai,
        })
    
    return JSONResponse({
        "total": len(task_storage._history),
        "limit": limit,
        "offset": offset,
        "tasks": result,
    })


@app.get("/api/status/{task_id}")
async def get_task_status(task_id: str):
    """获取任务状态（用于轮询）"""
    task = task_storage.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"任务不存在: {task_id}")
    
    result = {
        "task_id": task.task_id,
        "status": task.status.value,
        "progress": task.progress,
        "message": task.message,
        "created_at": task.created_at,
        "updated_at": task.updated_at,
    }
    
    if task.result:
        result["result"] = task.result
    
    if task.error:
        result["error"] = task.error
    
    return JSONResponse(result)


@app.post("/api/upload")
async def upload_and_review(
    file: UploadFile = File(...),
    use_ai: bool = Query(True, description="是否使用AI审查"),
    async_mode: bool = Query(False, description="是否使用异步模式"),
    template_id: str = Query(None, description="模板ID用于偏离度分析"),
    background_tasks: BackgroundTasks = None,
):
    """上传合同文件并执行审查"""
    file_id, upload_path, file_size = save_uploaded_file(file)
    
    logger.info(f"[上传审查] 文件: {file.filename}, 大小: {file_size} 字节, use_ai: {use_ai}")
    
    output_subdir = OUTPUT_DIR / file_id
    output_subdir.mkdir(exist_ok=True)
    
    if async_mode or file_size > 10 * 1024 * 1024:
        task_id = str(uuid.uuid4())[:12]
        task_storage.create_task(task_id, file.filename, file_size, use_ai, "review")
        
        background_tasks.add_task(
            async_review_task,
            task_id=task_id,
            filepath=upload_path,
            output_dir=str(output_subdir),
            use_ai=use_ai,
            template_id=template_id,
        )
        
        return JSONResponse({
            "task_id": task_id,
            "status": "pending",
            "message": "任务已提交，大文件已自动启用异步模式，请通过 /api/status/{task_id} 轮询进度",
            "is_async": True,
        })
    
    try:
        progress_messages = [
            "规则引擎正在扫描文字错误...",
            "规则引擎正在检测法律风险...",
            "AI 正在深度研读法律条文...",
            "AI 正在分析违约条款平衡性...",
            "AI 正在检查管辖权陷阱...",
        ]
        
        def progress_callback(prog, msg):
            pass
        
        result = review_contract(str(upload_path), str(output_subdir), use_ai=use_ai, progress_callback=progress_callback)
        response = result.to_dict()
        
        try:
            # 暂时禁用要素提取，避免用户反馈的"乱提取"问题
            # elements = extract_elements(result.paragraphs)
            # response["elements"] = elements.to_dict()
            # response["key_elements_table"] = elements.to_table_format()
            response["elements"] = {}
            response["key_elements_table"] = []
        except Exception as e:
            logger.warning(f"[要素提取] 失败: {e}")
            response["elements"] = {}
            response["key_elements_table"] = []
        
        try:
            dev_result = template_manager.analyze_deviation(result.paragraphs, template_id)
            response["template_info"] = dev_result
        except Exception as e:
            logger.warning(f"[偏离度分析] 失败: {e}")
            response["template_info"] = None
        
        if result.annotated_file:
            response["download_url"] = f"/api/download/{file_id}/{Path(result.annotated_file).name}"
        
        return JSONResponse(response)
    
    except Exception as e:
        import traceback
        logger.error(f"[同步审查] 失败: {traceback.format_exc()}")
        raise HTTPException(500, f"审查过程出错：{str(e)}")


@app.post("/api/upload/async")
async def upload_and_review_async(
    file: UploadFile = File(...),
    use_ai: bool = Query(True),
    template_id: str = Query(None),
    background_tasks: BackgroundTasks = None,
):
    """异步上传审查接口（始终返回 task_id）"""
    return await upload_and_review(
        file=file,
        use_ai=use_ai,
        async_mode=True,
        template_id=template_id,
        background_tasks=background_tasks,
    )


@app.post("/api/compare")
async def compare_two_files(
    file1: UploadFile = File(..., description="原始合同"),
    file2: UploadFile = File(..., description="修改后合同"),
    async_mode: bool = Query(False, description="是否使用异步模式"),
    background_tasks: BackgroundTasks = None,
):
    """比对两个合同版本（Smart Diff）"""
    compare_id = str(uuid.uuid4())[:8]
    
    _, path1, size1 = save_uploaded_file(file1, subdir=compare_id)
    _, path2, size2 = save_uploaded_file(file2, subdir=compare_id)
    
    total_size = size1 + size2
    
    logger.info(f"[文件比对] 文件1: {file1.filename} ({size1} 字节), 文件2: {file2.filename} ({size2} 字节)")
    
    if async_mode or total_size > 15 * 1024 * 1024:
        task_id = str(uuid.uuid4())[:12]
        task_storage.create_task(task_id, f"{file1.filename} vs {file2.filename}", total_size, False, "compare")
        
        background_tasks.add_task(
            async_compare_task,
            task_id=task_id,
            filepath1=path1,
            filepath2=path2,
            filename1=file1.filename,
            filename2=file2.filename,
        )
        
        return JSONResponse({
            "task_id": task_id,
            "status": "pending",
            "message": "比对任务已提交，请通过 /api/status/{task_id} 轮询进度",
            "is_async": True,
        })
    
    try:
        result = compare_contracts(path1, path2)
        response = result.to_dict()
        response["filename1"] = file1.filename
        response["filename2"] = file2.filename
        return JSONResponse(response)
    except Exception as e:
        import traceback
        logger.error(f"[同步比对] 失败: {traceback.format_exc()}")
        raise HTTPException(500, f"比对过程出错：{str(e)}")


@app.post("/api/compare/async")
async def compare_two_files_async(
    file1: UploadFile = File(...),
    file2: UploadFile = File(...),
    background_tasks: BackgroundTasks = None,
):
    """异步比对接口"""
    return await compare_two_files(
        file1=file1,
        file2=file2,
        async_mode=True,
        background_tasks=background_tasks,
    )


@app.post("/api/export")
async def export_report_api(
    request: Request,
):
    """导出审查报告"""
    try:
        body = await request.json()
        result_data = body.get("result_data")
        format_type = body.get("format", "docx").lower()
        
        if not result_data:
            raise HTTPException(400, "缺少 result_data")
        
        export_id = str(uuid.uuid4())[:8]
        filename = f"contract_review_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{format_type}"
        output_path = REPORTS_DIR / filename
        
        output_path = export_report(result_data, str(output_path), format_type)
        
        actual_filename = Path(output_path).name
        
        return JSONResponse({
            "status": "success",
            "download_url": f"/api/reports/{actual_filename}",
            "filename": actual_filename,
        })
        
    except Exception as e:
        import traceback
        logger.error(f"[导出报告] 失败: {traceback.format_exc()}")
        raise HTTPException(500, f"导出失败：{str(e)}")


@app.get("/api/reports/{filename}")
async def download_report(filename: str):
    """下载导出的报告"""
    filepath = REPORTS_DIR / filename
    if not filepath.exists():
        raise HTTPException(404, "报告不存在")
    return FileResponse(
        str(filepath),
        filename=filename,
        media_type="application/octet-stream",
    )


@app.get("/api/download/{file_id}/{filename}")
async def download_file(file_id: str, filename: str):
    """下载标注后的文件"""
    filepath = OUTPUT_DIR / file_id / filename
    if not filepath.exists():
        raise HTTPException(404, "文件不存在")
    return FileResponse(
        str(filepath),
        filename=filename,
        media_type="application/octet-stream",
    )


@app.get("/api/templates")
async def list_templates():
    """列出所有模板"""
    templates_list = template_manager.list_templates()
    standard_clauses = template_manager.get_standard_clauses()
    
    return JSONResponse({
        "templates": templates_list,
        "standard_clauses": standard_clauses,
    })


@app.post("/api/templates")
async def add_template(
    name: str = Form(...),
    description: str = Form(""),
    category: str = Form("通用"),
    clauses: str = Form("[]"),
    admin: dict = Depends(get_current_admin),
):
    """添加新模板"""
    try:
        clauses_data = json.loads(clauses)
    except json.JSONDecodeError:
        clauses_data = []
    
    template_id = template_manager.add_template(
        name=name,
        description=description,
        category=category,
        clauses=clauses_data,
    )
    
    logger.info(f"[模板管理] 管理员 {admin.get('username')} 添加模板: {name}")
    
    return JSONResponse({
        "status": "success",
        "template_id": template_id,
    })


@app.delete("/api/templates/{template_id}")
async def delete_template(template_id: str, admin: dict = Depends(get_current_admin)):
    """删除模板"""
    success = template_manager.delete_template(template_id)
    if not success:
        raise HTTPException(404, "模板不存在")
    
    logger.info(f"[模板管理] 管理员 {admin.get('username')} 删除模板: {template_id}")
    
    return JSONResponse({"status": "deleted", "template_id": template_id})


@app.get("/api/logs")
async def get_logs(
    limit: int = Query(100, ge=1, le=1000),
    admin: dict = Depends(get_current_admin)
):
    """获取日志"""
    log_file = LOGS_DIR / "app.log"
    ai_log_file = LOGS_DIR / "ai_calls.log"
    
    result = {
        "app_logs": [],
        "ai_logs": [],
    }
    
    if log_file.exists():
        try:
            with open(log_file, "r", encoding="utf-8") as f:
                lines = f.readlines()
                result["app_logs"] = [line.strip() for line in lines[-limit:]]
        except Exception:
            pass
    
    if ai_log_file.exists():
        try:
            with open(ai_log_file, "r", encoding="utf-8") as f:
                lines = f.readlines()
                result["ai_logs"] = [line.strip() for line in lines[-limit:]]
        except Exception:
            pass
    
    return JSONResponse(result)


@app.delete("/api/tasks/{task_id}")
async def delete_task(task_id: str, admin: dict = Depends(get_current_admin)):
    """删除任务"""
    success = task_storage.delete_task(task_id)
    if not success:
        raise HTTPException(404, "任务不存在")
    
    logger.info(f"[任务管理] 管理员 {admin.get('username')} 删除任务: {task_id}")
    
    return JSONResponse({"status": "deleted", "task_id": task_id})


@app.delete("/api/storage/clear")
async def clear_storage(admin: dict = Depends(get_current_admin)):
    """清除所有存储数据（调试用）"""
    try:
        shutil.rmtree(UPLOAD_DIR)
        shutil.rmtree(OUTPUT_DIR)
        shutil.rmtree(REPORTS_DIR)
        
        UPLOAD_DIR.mkdir(exist_ok=True)
        OUTPUT_DIR.mkdir(exist_ok=True)
        REPORTS_DIR.mkdir(exist_ok=True)
        
        storage_file = Path(__file__).parent / "task_storage.json"
        if storage_file.exists():
            storage_file.unlink()
        
        logger.warning(f"[存储清理] 管理员 {admin.get('username')} 清除了所有存储数据")
        
        return JSONResponse({
            "status": "cleared",
            "message": "所有存储数据已清除"
        })
    except Exception as e:
        raise HTTPException(500, f"清除失败：{str(e)}")


@app.get("/api/config/info")
async def get_config_info(admin: dict = Depends(get_current_admin)):
    """获取配置信息（仅管理员）"""
    return JSONResponse(config.to_dict())


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理器"""
    logger.error(f"[全局异常] {request.method} {request.url}")
    logger.error(f"[全局异常] 类型: {type(exc).__name__}")
    logger.error(f"[全局异常] 信息: {str(exc)}")
    import traceback
    logger.error(f"[全局异常] 堆栈:\n{traceback.format_exc()}")
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "服务器内部错误",
            "detail": str(exc) if config.app.debug else "请联系管理员",
        }
    )


if __name__ == "__main__":
    import uvicorn
    logger.info("=" * 60)
    logger.info(f"合同审查平台 v{config.app.version} 启动中...")
    logger.info(f"主页面: http://{config.app.host}:{config.app.port}")
    logger.info(f"管理后台: http://{config.app.host}:{config.app.port}/admin")
    logger.info(f"API 文档: http://{config.app.host}:{config.app.port}/docs")
    logger.info(f"AI Provider: {config.ai.provider}")
    if config.ai.has_any_provider():
        logger.info("[AI] 已配置真实 AI 服务")
    else:
        logger.info("[AI] 使用 Mock 模式（演示）")
    logger.info("=" * 60)
    
    uvicorn.run(app, host=config.app.host, port=config.app.port)
