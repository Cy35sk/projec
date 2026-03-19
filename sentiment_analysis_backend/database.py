# -*- coding: utf-8 -*-
"""
数据库管理模块
使用SQLite存储任务信息和分析结果
"""

import os
import json
import sqlite3
from datetime import datetime
from typing import List, Dict, Any, Optional
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class DatabaseManager:
    """数据库管理类"""
    
    def __init__(self, db_path: str = "sentiment_analysis.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """初始化数据库"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 创建任务表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    keyword TEXT NOT NULL,
                    analysis_type TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    error_message TEXT,
                    results_count INTEGER DEFAULT 0
                )
            ''')
            
            # 创建分析结果表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS analysis_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT NOT NULL,
                    data_index INTEGER NOT NULL,
                    original_data TEXT NOT NULL,
                    sentiment_score REAL,
                    sentiment_label TEXT,
                    confidence REAL,
                    language TEXT,
                    FOREIGN KEY (task_id) REFERENCES tasks (task_id)
                )
            ''')
            
            # 创建可视化结果表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS visualizations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT NOT NULL,
                    visualization_type TEXT NOT NULL,
                    image_data TEXT,
                    statistics TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (task_id) REFERENCES tasks (task_id)
                )
            ''')
            
            conn.commit()
            conn.close()
            
            logger.info("数据库初始化完成")
        
        except Exception as e:
            logger.error(f"数据库初始化失败: {str(e)}")
    
    def create_task(self, task_id: str, keyword: str, analysis_type: str) -> bool:
        """
        创建新任务
        
        Args:
            task_id: 任务ID
            keyword: 关键词
            analysis_type: 分析类型
        
        Returns:
            是否成功
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO tasks (task_id, keyword, analysis_type, status)
                VALUES (?, ?, ?, 'pending')
            ''', (task_id, keyword, analysis_type))
            
            conn.commit()
            conn.close()
            
            logger.info(f"创建任务: {task_id}")
            return True
        
        except Exception as e:
            logger.error(f"创建任务失败: {str(e)}")
            return False
    
    def update_task_status(
        self,
        task_id: str,
        status: str,
        error_message: Optional[str] = None,
        results_count: Optional[int] = None
    ) -> bool:
        """
        更新任务状态
        
        Args:
            task_id: 任务ID
            status: 状态
            error_message: 错误信息
            results_count: 结果数量
        
        Returns:
            是否成功
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if error_message is not None:
                cursor.execute('''
                    UPDATE tasks
                    SET status = ?, error_message = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE task_id = ?
                ''', (status, error_message, task_id))
            elif results_count is not None:
                cursor.execute('''
                    UPDATE tasks
                    SET status = ?, results_count = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE task_id = ?
                ''', (status, results_count, task_id))
            else:
                cursor.execute('''
                    UPDATE tasks
                    SET status = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE task_id = ?
                ''', (status, task_id))
            
            conn.commit()
            conn.close()
            
            logger.info(f"更新任务 {task_id} 状态: {status}")
            return True
        
        except Exception as e:
            logger.error(f"更新任务状态失败: {str(e)}")
            return False
    
    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """
        获取任务信息
        
        Args:
            task_id: 任务ID
        
        Returns:
            任务信息字典
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT task_id, keyword, analysis_type, status, created_at, updated_at, error_message, results_count
                FROM tasks
                WHERE task_id = ?
            ''', (task_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    'task_id': row[0],
                    'keyword': row[1],
                    'analysis_type': row[2],
                    'status': row[3],
                    'created_at': row[4],
                    'updated_at': row[5],
                    'error_message': row[6],
                    'results_count': row[7]
                }
            
            return None
        
        except Exception as e:
            logger.error(f"获取任务失败: {str(e)}")
            return None
    
    def save_analysis_results(self, task_id: str, analysis_results: List[Dict[str, Any]]) -> bool:
        """
        保存分析结果
        
        Args:
            task_id: 任务ID
            analysis_results: 分析结果列表
        
        Returns:
            是否成功
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 插入分析结果
            for index, result in enumerate(analysis_results):
                original_data = json.dumps({
                    '用户昵称': result.get('用户昵称', ''),
                    '发布时间': result.get('发布时间', ''),
                    '微博内容': result.get('微博内容', ''),
                    '转发数': result.get('转发数', 0),
                    '评论数': result.get('评论数', 0),
                    '点赞数': result.get('点赞数', 0),
                    '微博链接': result.get('微博链接', '')
                }, ensure_ascii=False)
                
                cursor.execute('''
                    INSERT INTO analysis_results (
                        task_id, data_index, original_data, sentiment_score,
                        sentiment_label, confidence, language
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    task_id,
                    index,
                    original_data,
                    result.get('情感得分'),
                    result.get('情感标签'),
                    result.get('置信度'),
                    result.get('语言')
                ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"保存任务 {task_id} 的分析结果: {len(analysis_results)} 条")
            
            # 更新任务状态
            self.update_task_status(task_id, 'completed', results_count=len(analysis_results))
            
            return True
        
        except Exception as e:
            logger.error(f"保存分析结果失败: {str(e)}")
            # 更新任务状态为失败
            self.update_task_status(task_id, 'failed', error_message=str(e))
            return False
    
    def save_visualizations(
        self,
        task_id: str,
        visualizations: Dict[str, Any]
    ) -> bool:
        """
        保存可视化结果
        
        Args:
            task_id: 任务ID
            visualizations: 可视化结果
        
        Returns:
            是否成功
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 保存词云图
            if 'wordcloud' in visualizations:
                cursor.execute('''
                    INSERT INTO visualizations (task_id, visualization_type, image_data)
                    VALUES (?, 'wordcloud', ?)
                ''', (task_id, visualizations['wordcloud']))
            
            # 保存情感分布饼图
            if 'sentiment_pie' in visualizations:
                cursor.execute('''
                    INSERT INTO visualizations (task_id, visualization_type, image_data)
                    VALUES (?, 'sentiment_pie', ?)
                ''', (task_id, visualizations['sentiment_pie']))
            
            # 保存情感分布柱状图
            if 'sentiment_bar' in visualizations:
                cursor.execute('''
                    INSERT INTO visualizations (task_id, visualization_type, image_data)
                    VALUES (?, 'sentiment_bar', ?)
                ''', (task_id, visualizations['sentiment_bar']))
            
            # 保存趋势图
            if 'trend_line' in visualizations:
                cursor.execute('''
                    INSERT INTO visualizations (task_id, visualization_type, image_data)
                    VALUES (?, 'trend_line', ?)
                ''', (task_id, visualizations['trend_line']))
            
            # 保存统计信息
            if 'statistics' in visualizations:
                cursor.execute('''
                    INSERT INTO visualizations (task_id, visualization_type, statistics)
                    VALUES (?, 'statistics', ?)
                ''', (task_id, json.dumps(visualizations['statistics'], ensure_ascii=False)))
            
            conn.commit()
            conn.close()
            
            logger.info(f"保存任务 {task_id} 的可视化结果")
            return True
        
        except Exception as e:
            logger.error(f"保存可视化结果失败: {str(e)}")
            return False
    
    def get_analysis_results(self, task_id: str, limit: Optional[int] = None) -> Dict[str, Any]:
        """
        获取分析结果
        
        Args:
            task_id: 任务ID
            limit: 限制结果数量
        
        Returns:
            分析结果字典
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 获取统计信息
            cursor.execute('''
                SELECT statistics FROM visualizations
                WHERE task_id = ? AND visualization_type = 'statistics'
            ''', (task_id,))
            
            statistics_row = cursor.fetchone()
            statistics = json.loads(statistics_row[0]) if statistics_row else {}
            
            # 获取可视化图表
            visualizations = {}
            cursor.execute('''
                SELECT visualization_type, image_data FROM visualizations
                WHERE task_id = ? AND image_data IS NOT NULL
            ''', (task_id,))
            
            for row in cursor.fetchall():
                visualizations[row[0]] = row[1]
            
            # 获取详细结果（可选）
            details = []
            if limit != 0:  # limit=0表示不获取详情
                query = '''
                    SELECT data_index, original_data, sentiment_score, 
                           sentiment_label, confidence, language
                    FROM analysis_results
                    WHERE task_id = ?
                    ORDER BY data_index
                '''
                
                if limit:
                    query += f' LIMIT {limit}'
                
                cursor.execute(query, (task_id,))
                
                for row in cursor.fetchall():
                    details.append({
                        'index': row[0],
                        'original_data': json.loads(row[1]),
                        'sentiment_score': row[2],
                        'sentiment_label': row[3],
                        'confidence': row[4],
                        'language': row[5]
                    })
            
            conn.close()
            
            return {
                'statistics': statistics,
                'visualizations': visualizations,
                'details': details,
                'details_count': len(details)
            }
        
        except Exception as e:
            logger.error(f"获取分析结果失败: {str(e)}")
            return {}
    
    def get_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        """
        获取历史记录
        
        Args:
            limit: 限制数量
        
        Returns:
            历史记录列表
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT task_id, keyword, analysis_type, status, 
                       created_at, updated_at, results_count
                FROM tasks
                ORDER BY created_at DESC
                LIMIT ?
            ''', (limit,))
            
            rows = cursor.fetchall()
            conn.close()
            
            history = []
            for row in rows:
                history.append({
                    'task_id': row[0],
                    'keyword': row[1],
                    'analysis_type': row[2],
                    'status': row[3],
                    'created_at': row[4],
                    'updated_at': row[5],
                    'results_count': row[6]
                })
            
            return history
        
        except Exception as e:
            logger.error(f"获取历史记录失败: {str(e)}")
            return []
    
    def delete_task(self, task_id: str) -> bool:
        """
        删除任务
        
        Args:
            task_id: 任务ID
        
        Returns:
            是否成功
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 删除相关数据
            cursor.execute('DELETE FROM analysis_results WHERE task_id = ?', (task_id,))
            cursor.execute('DELETE FROM visualizations WHERE task_id = ?', (task_id,))
            cursor.execute('DELETE FROM tasks WHERE task_id = ?', (task_id,))
            
            conn.commit()
            conn.close()
            
            logger.info(f"删除任务: {task_id}")
            return True
        
        except Exception as e:
            logger.error(f"删除任务失败: {str(e)}")
            return False
    

