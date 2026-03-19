#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
情感舆论分析系统 - FastAPI 后端服务
提供API接口给网页版前端调用
"""

import os
import sys
import uuid
import asyncio
from datetime import datetime
from typing import Optional, Dict, Any, List
from pathlib import Path

from fastapi import FastAPI, HTTPException, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn

# 导入自定义模块
from sentiment_analyzer import SentimentAnalyzer
from database import DatabaseManager


class AnalysisRequest(BaseModel):
    """分析请求模型"""
    keyword: str
    analysis_type: str = "weibo"  # weibo/twitter/news/custom
    max_count: int = 100


class AnalysisTask(BaseModel):
    """分析任务模型"""
    task_id: str
    status: str  # pending, running, completed, failed
    keyword: str
    analysis_type: str
    created_at: str
    completed_at: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None


app = FastAPI(
    title="情感舆论分析API",
    description="为网页版前端提供情感分析服务",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件目录 - 用于提供可视化图表图片
app.mount("/visualizations", StaticFiles(directory="visualizations"), name="visualizations")

# 全局变量
tasks: Dict[str, AnalysisTask] = {}
analyzer = SentimentAnalyzer()
db_manager = DatabaseManager()


def generate_task_id() -> str:
    """生成任务ID"""
    return str(uuid.uuid4())


async def run_analysis(task_id: str, keyword: str, analysis_type: str, max_count: int):
    """运行情感分析任务"""
    try:
        # 更新任务状态为运行中
        tasks[task_id].status = "running"
        
        print(f"[任务 {task_id}] 开始分析关键词: {keyword}")
        
        # 根据分析类型获取数据
        if analysis_type == "weibo":
            # 模拟微博数据抓取
            raw_data = analyzer.fetch_weibo_data(keyword, max_count)
        elif analysis_type == "news":
            # 模拟新闻数据
            raw_data = analyzer.fetch_news_data(keyword, max_count)
        else:
            # 默认使用模拟数据
            raw_data = analyzer.generate_mock_data(keyword, max_count)
        
        print(f"[任务 {task_id}] 获取到 {len(raw_data)} 条数据")
        
        # 执行情感分析
        analysis_result = analyzer.analyze_sentiment(raw_data)
        
        # 生成可视化
        viz_paths = analyzer.generate_visualizations(analysis_result, task_id)
        
        # 更新任务结果
        tasks[task_id].status = "completed"
        tasks[task_id].completed_at = datetime.now().isoformat()
        tasks[task_id].result = {
            "total_count": len(raw_data),
            "sentiment_stats": analysis_result["sentiment_stats"],
            "time_range": analysis_result["time_range"],
            "keyword": keyword,
            "analysis_type": analysis_type,
            "visualizations": viz_paths,
            "analysis_results": analysis_result.get("analysis_results", [])
        }
        
        print(f"[任务 {task_id}] 分析完成")
        
    except Exception as e:
        print(f"[任务 {task_id}] 分析失败: {str(e)}")
        tasks[task_id].status = "failed"
        tasks[task_id].error_message = str(e)


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "情感舆论分析API",
        "version": "1.0.0",
        "endpoints": {
            "docs": "/docs",
            "analyze": "/api/v1/analyze",
            "task_status": "/api/v1/task/{task_id}"
        }
    }


@app.post("/api/v1/analyze", response_model=AnalysisTask)
async def start_analysis(request: AnalysisRequest, background_tasks: BackgroundTasks):
    """开始情感分析任务"""
    try:
        # 生成任务ID
        task_id = generate_task_id()
        
        # 创建任务
        task = AnalysisTask(
            task_id=task_id,
            status="pending",
            keyword=request.keyword,
            analysis_type=request.analysis_type,
            created_at=datetime.now().isoformat()
        )
        
        tasks[task_id] = task
        
        # 添加后台任务
        background_tasks.add_task(
            run_analysis,
            task_id,
            request.keyword,
            request.analysis_type,
            request.max_count
        )
        
        return task
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/task/{task_id}", response_model=AnalysisTask)
async def get_task_status(task_id: str):
    """获取任务状态"""
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return tasks[task_id]


@app.get("/api/v1/tasks")
async def list_tasks(limit: int = Query(10, ge=1, le=100)):
    """获取任务列表"""
    task_list = list(tasks.values())
    task_list.sort(key=lambda x: x.created_at, reverse=True)
    
    return {
        "total": len(task_list),
        "tasks": task_list[:limit]
    }


@app.delete("/api/v1/task/{task_id}")
async def delete_task(task_id: str):
    """删除任务"""
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    del tasks[task_id]
    
    return {"message": "任务已删除", "task_id": task_id}


@app.get("/api/v1/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "tasks_count": len(tasks)
    }


if __name__ == "__main__":
    # 确保输出目录存在
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)
    
    viz_dir = Path("visualizations")
    viz_dir.mkdir(exist_ok=True)
    
    print("=" * 60)
    print("情感舆论分析API服务")
    print(f"启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
