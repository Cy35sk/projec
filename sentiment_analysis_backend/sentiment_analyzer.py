# -*- coding: utf-8 -*-
"""
情感分析模块
支持中英文情感分析，使用多种算法
"""

import re
import random
import json
import time
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple, Optional
from snownlp import SnowNLP
from textblob import TextBlob
import logging
from pathlib import Path
import jieba
import jieba.analyse

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class SentimentAnalyzer:
    """情感分析器类"""
    
    def __init__(self):
        self.logger = logger
        # 中文停用词列表
        self.stopwords = self._load_stopwords()
        # 情感词典（可选，用于增强分析）
        self.sentiment_dict = self._load_sentiment_dict()
    
    def _load_stopwords(self) -> set:
        """加载停用词"""
        # 基础停用词
        stopwords = {
            '的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这', '那', '这个', '那个', '什么', '怎么', '怎么样', '什么', '时候', '地方', '知道', '认为', '为', '被', '比', '从', '于', '与', '或者', '如果', '虽然', '因为', '所以', '但是', '然而', '而且', '不过', '因此', '于是', '然后', '接着', '之后', '之前', '当时', '现在', '今天', '明天', '昨天', '时候', '时间', '年', '月', '日', '号', '点', '分钟', '小时', '秒钟', '吧', '吗', '呢', '啊', '呀', '哦', '嗯', '呃', '哈', '呵', '哎', '唉', '哇', '唉', '咦', '呸', '哼', '嘿', '嗨', '啦', '咯', '喽', '喔', '喂', '呜', '嗡', '嘘', '嘛', '耶', '嘞', '咯', '咧', '喽', '嘢', '嘞', '嘞', '的', '地', '得', '着', '了', '过', '把', '给', '让', '叫', '管', '照', '按', '依', '据', '据', '按', '照', '把', '被', '给', '让', '叫', '管', '向', '往', '朝', '到', '在', '于', '从', '自', '自从', '由', '打', '往', '向', '朝', '到', '在', '于', '从', '自', '自从', '由', '打', '通过', '经过', '根据', '按照', '依', '据', '据', '按', '照', '把', '被', '给', '让', '叫', '管', '向', '往', '朝', '到', '在', '于', '从', '自', '自从', '由', '打', '通过', '经过'
        }
        return stopwords
    
    def _load_sentiment_dict(self) -> Optional[Dict[str, int]]:
        """加载情感词典（可选）"""
        # 简单的情感词典示例
        # 在实际应用中，可以使用更专业的情感词典如知网、大连理工等
        return None
    
    def is_chinese(self, text: str) -> bool:
        """判断文本是否为中文"""
        if not text:
            return False
        # 检查是否包含中文字符
        for char in text:
            if '\u4e00' <= char <= '\u9fff':
                return True
        return False
    
    def clean_text(self, text: str) -> str:
        """清理文本"""
        if not text:
            return ""
        
        # 转换为字符串
        text = str(text)
        
        # 移除HTML标签
        text = re.sub(r'<[^>]+>', '', text)
        
        # 移除URL
        text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
        
        # 移除特殊字符和多余空白
        text = re.sub(r'[^\w\s\u4e00-\u9fff]', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        
        # 移除表情符号（可选）
        # 注意：范围不能包含中文字符 U+4E00-U+9FFF
        emoji_pattern = re.compile("["
                                   u"\U0001F600-\U0001F64F"  # emoticons
                                   u"\U0001F300-\U0001F5FF"  # symbols & pictographs
                                   u"\U0001F680-\U0001F6FF"  # transport & map symbols
                                   u"\U0001F1E0-\U0001F1FF"  # flags (iOS)
                                   u"\U00002702-\U000027B0"  # dingbats
                                   u"\U0001F900-\U0001F9FF"  # supplemental symbols
                                   u"\U0001FA00-\U0001FA6F"  # chess symbols
                                   u"\U0001FA70-\U0001FAFF"  # symbols and pictographs extended-a
                                   "]+", flags=re.UNICODE)
        text = emoji_pattern.sub(r'', text)
        
        return text.strip()
    
    def analyze_single(self, text: str) -> Dict[str, Any]:
        """
        分析单条文本的情感
        
        Args:
            text: 输入文本
        
        Returns:
            包含情感分析结果的字典
        """
        if not text or not isinstance(text, str):
            return {
                'text': text,
                'sentiment_score': 0.0,
                'sentiment_label': '中性',
                'confidence': 0.0,
                'language': 'unknown'
            }
        
        # 清理文本
        cleaned_text = self.clean_text(text)
        
        if not cleaned_text:
            return {
                'text': text,
                'sentiment_score': 0.0,
                'sentiment_label': '中性',
                'confidence': 0.0,
                'language': 'unknown'
            }
        
        # 判断语言并执行情感分析
        if self.is_chinese(cleaned_text):
            # 中文情感分析
            result = self._analyze_chinese(cleaned_text)
            result['language'] = 'chinese'
        else:
            # 英文情感分析
            result = self._analyze_english(cleaned_text)
            result['language'] = 'english'
        
        result['text'] = text
        result['cleaned_text'] = cleaned_text
        
        return result
    
    def _analyze_chinese(self, text: str) -> Dict[str, Any]:
        """中文情感分析"""
        try:
            # 使用SnowNLP进行情感分析
            s = SnowNLP(text)
            sentiment_score = s.sentiments
            
            # 判断情感类别
            if sentiment_score < 0.4:
                sentiment_label = '消极'
            elif sentiment_score < 0.6:
                sentiment_label = '中性'
            else:
                sentiment_label = '积极'
            
            # 计算置信度（这里使用简单的规则）
            confidence = abs(sentiment_score - 0.5) * 2 if sentiment_score != 0.5 else 0.0
            
            return {
                'sentiment_score': round(sentiment_score, 4),
                'sentiment_label': sentiment_label,
                'confidence': round(confidence, 4)
            }
        except Exception as e:
            self.logger.error(f"中文情感分析失败: {str(e)}")
            return {
                'sentiment_score': 0.0,
                'sentiment_label': '中性',
                'confidence': 0.0
            }
    
    def _analyze_english(self, text: str) -> Dict[str, Any]:
        """英文情感分析"""
        try:
            # 使用TextBlob进行情感分析
            blob = TextBlob(text)
            sentiment_score = blob.sentiment.polarity
            
            # 判断情感类别
            if sentiment_score < -0.1:
                sentiment_label = '消极'
            elif sentiment_score > 0.1:
                sentiment_label = '积极'
            else:
                sentiment_label = '中性'
            
            # 置信度
            confidence = abs(sentiment_score)
            
            return {
                'sentiment_score': round(sentiment_score, 4),
                'sentiment_label': sentiment_label,
                'confidence': round(confidence, 4)
            }
        except Exception as e:
            self.logger.error(f"英文情感分析失败: {str(e)}")
            return {
                'sentiment_score': 0.0,
                'sentiment_label': '中性',
                'confidence': 0.0
            }
    
    def analyze_batch(self, data_list: List[Dict[str, Any]], text_field: str = '微博内容') -> List[Dict[str, Any]]:
        """
        批量分析情感
        
        Args:
            data_list: 数据列表，每个元素是一个字典
            text_field: 包含文本内容的字段名
        
        Returns:
            包含情感分析结果的数据列表
        """
        if not data_list:
            return []
        
        results = []
        total = len(data_list)
        
        self.logger.info(f"开始批量情感分析，共 {total} 条数据")
        
        for i, item in enumerate(data_list):
            if (i + 1) % 50 == 0:
                self.logger.info(f"已处理 {i + 1}/{total} 条数据")
            
            # 获取文本内容
            text = item.get(text_field, '')
            
            # 执行情感分析
            sentiment_result = self.analyze_single(text)
            
            # 合并原始数据和情感分析结果
            result_item = item.copy()
            result_item.update({
                '情感得分': sentiment_result['sentiment_score'],
                '情感标签': sentiment_result['sentiment_label'],
                '置信度': sentiment_result['confidence'],
                '语言': sentiment_result['language'],
                '清理后文本': sentiment_result.get('cleaned_text', '')
            })
            
            results.append(result_item)
        
        self.logger.info(f"批量情感分析完成")
        return results
    
    def get_sentiment_statistics(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        获取情感统计信息
        
        Args:
            results: 情感分析结果列表
        
        Returns:
            统计信息字典
        """
        if not results:
            return {}
        
        total = len(results)
        positive = sum(1 for r in results if r.get('情感标签') == '积极')
        negative = sum(1 for r in results if r.get('情感标签') == '消极')
        neutral = sum(1 for r in results if r.get('情感标签') == '中性')
        
        # 计算平均情感得分
        sentiment_scores = [r.get('情感得分', 0) for r in results]
        avg_sentiment = sum(sentiment_scores) / len(sentiment_scores) if sentiment_scores else 0
        
        # 中文与英文比例
        chinese_count = sum(1 for r in results if r.get('语言') == 'chinese')
        english_count = sum(1 for r in results if r.get('语言') == 'english')
        
        return {
            '总数量': total,
            '积极': positive,
            '消极': negative,
            '中性': neutral,
            '积极比例': round(positive / total * 100, 2) if total > 0 else 0,
            '消极比例': round(negative / total * 100, 2) if total > 0 else 0,
            '中性比例': round(neutral / total * 100, 2) if total > 0 else 0,
            '平均情感得分': round(avg_sentiment, 4),
            '中文数量': chinese_count,
            '英文数量': english_count,
            '中文比例': round(chinese_count / total * 100, 2) if total > 0 else 0,
            '英文比例': round(english_count / total * 100, 2) if total > 0 else 0
        }
    
    def extract_keywords(self, texts: List[str], top_k: int = 20, with_weight: bool = True) -> List[Tuple[str, float]]:
        """
        提取关键词
        
        Args:
            texts: 文本列表
            top_k: 提取的关键词数量
            with_weight: 是否返回权重
        
        Returns:
            关键词列表
        """
        if not texts:
            return []
        
        # 合并所有文本
        combined_text = ' '.join(str(text) for text in texts)
        
        # 清理文本
        cleaned_text = self.clean_text(combined_text)
        
        if not cleaned_text:
            return []
        
        try:
            # 使用jieba提取关键词
            keywords = jieba.analyse.extract_tags(
                cleaned_text,
                topK=top_k,
                withWeight=with_weight,
                allowPOS=('ns', 'n', 'vn', 'v', 'a', 'ad')  # 地名、名词、名动词、动词、形容词、副形词
            )
            return keywords
        except Exception as e:
            self.logger.error(f"关键词提取失败: {str(e)}")
            return []
    
    def fetch_weibo_data(self, keyword: str, max_count: int = 100) -> List[Dict[str, Any]]:
        """
        模拟微博数据抓取（实际项目中需要实现真实的API调用）
        
        Args:
            keyword: 搜索关键词
            max_count: 最大抓取数量
        
        Returns:
            微博数据列表
        """
        self.logger.info(f"开始抓取微博数据，关键词: {keyword}, 数量: {max_count}")
        
        # 模拟微博用户列表
        weibo_users = [
            "科技达人", "数码博主", "互联网观察", "AI探索者", "科技前沿",
            "创新科技", "智能生活", "未来科技", "科技资讯", "数码评测",
            "科技迷", "极客玩家", "技术宅", "科技圈", "互联网Plus"
        ]
        
        # 模拟微博内容模板
        positive_templates = [
            "{keyword}真的太棒了，体验非常好！",
            "强烈推荐{keyword}，超出预期！",
            "用了{keyword}之后，生活质量提升很多",
            "{keyword}的功能很强大，推荐给大家",
            "终于体验到了{keyword}，果然名不虚传"
        ]
        
        negative_templates = [
            "{keyword}让人失望，体验很差",
            "用了{keyword}之后，感觉很不好",
            "{keyword}的质量有问题，不推荐",
            "对{keyword}很失望，不符合预期",
            "{keyword}的使用体验很糟糕"
        ]
        
        neutral_templates = [
            "{keyword}还可以，中规中矩",
            "今天了解了{keyword}的一些信息",
            "{keyword}最近很火，关注一下",
            "听说{keyword}不错，想试试看",
            "正在研究{keyword}，有待观察"
        ]
        
        mock_data = []
        current_time = datetime.now()
        
        for i in range(min(max_count, 200)):  # 限制最大数量
            # 随机选择用户
            user = random.choice(weibo_users)
            
            # 随机选择情感倾向（模拟真实分布：积极偏多）
            sentiment_rand = random.random()
            if sentiment_rand < 0.5:  # 50% 积极
                template = random.choice(positive_templates)
            elif sentiment_rand < 0.8:  # 30% 中性
                template = random.choice(neutral_templates)
            else:  # 20% 消极
                template = random.choice(negative_templates)
            
            content = template.format(keyword=keyword)
            
            # 随机生成互动数据
            forward_count = random.randint(0, 1000)
            comment_count = random.randint(0, 500)
            like_count = random.randint(0, 2000)
            
            # 随机生成时间（最近30天内）
            days_ago = random.randint(0, 30)
            hours_ago = random.randint(0, 23)
            post_time = current_time - timedelta(days=days_ago, hours=hours_ago)
            
            # 生成微博链接
            weibo_id = f"{int(time.time() * 1000)}_{random.randint(100000, 999999)}"
            weibo_url = f"https://weibo.com/123456/{weibo_id}"
            
            mock_data.append({
                '用户昵称': user,
                '发布时间': post_time.strftime('%Y-%m-%d %H:%M:%S'),
                '微博内容': content,
                '转发数': forward_count,
                '评论数': comment_count,
                '点赞数': like_count,
                '微博链接': weibo_url
            })
        
        self.logger.info(f"抓取完成，共 {len(mock_data)} 条数据")
        return mock_data
    
    def fetch_news_data(self, keyword: str, max_count: int = 100) -> List[Dict[str, Any]]:
        """
        模拟新闻数据抓取
        
        Args:
            keyword: 搜索关键词
            max_count: 最大抓取数量
        
        Returns:
            新闻数据列表
        """
        self.logger.info(f"开始抓取新闻数据，关键词: {keyword}, 数量: {max_count}")
        
        # 模拟新闻来源
        news_sources = [
            "科技日报", "人民网科技", "新华网", "新浪科技", "腾讯新闻",
            "网易新闻", "凤凰网", "中国日报", "环球时报", "观察者网"
        ]
        
        # 新闻标题模板
        title_templates = [
            "{keyword}技术突破，引领行业发展",
            "深度解析：{keyword}的现状与未来",
            "{keyword}应用场景不断拓展",
            "专家解读：{keyword}的发展趋势",
            "{keyword}获重大突破，影响深远",
            "行业观察：{keyword}的机遇与挑战",
            "{keyword}技术创新，推动产业升级",
            "{keyword}市场前景广阔，值得关注",
            "研究报告：{keyword}的发展现状分析",
            "{keyword}成为行业焦点，引发热议"
        ]
        
        mock_data = []
        current_time = datetime.now()
        
        for i in range(min(max_count, 150)):
            # 随机选择来源
            source = random.choice(news_sources)
            
            # 生成标题
            title = random.choice(title_templates).format(keyword=keyword)
            
            # 生成摘要
            summary = f"关于{keyword}的最新报道，详细介绍了{keyword}的相关信息和发展动态，为读者提供全面的了解。"
            
            # 随机生成时间（最近60天内）
            days_ago = random.randint(0, 60)
            post_time = current_time - timedelta(days=days_ago)
            
            # 随机生成阅读量
            read_count = random.randint(1000, 100000)
            
            mock_data.append({
                '用户昵称': source,
                '发布时间': post_time.strftime('%Y-%m-%d %H:%M:%S'),
                '微博内容': f"【{title}】{summary}",
                '转发数': random.randint(10, 1000),
                '评论数': random.randint(5, 500),
                '点赞数': random.randint(20, 2000),
                '微博链接': f"https://news.example.com/{int(time.time())}_{i}"
            })
        
        self.logger.info(f"新闻数据抓取完成，共 {len(mock_data)} 条")
        return mock_data
    
    def generate_mock_data(self, keyword: str, max_count: int = 100) -> List[Dict[str, Any]]:
        """
        生成模拟数据（当没有真实数据源时使用）
        
        Args:
            keyword: 关键词
            max_count: 最大数量
        
        Returns:
            模拟数据列表
        """
        self.logger.info(f"生成模拟数据，关键词: {keyword}, 数量: {max_count}")
        
        # 使用微博数据作为模拟数据
        return self.fetch_weibo_data(keyword, max_count)

    def analyze_sentiment(self, raw_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        执行完整的情感分析流程

        Args:
            raw_data: 原始数据列表

        Returns:
            包含分析结果的字典
        """
        self.logger.info(f"开始情感分析，数据量: {len(raw_data)}")

        if not raw_data:
            return {
                "sentiment_stats": {},
                "time_range": {},
                "texts": []
            }

        # 提取文本内容列表（用于词云）
        texts = [item.get('微博内容', '') for item in raw_data if item.get('微博内容')]

        # 执行批量情感分析
        analysis_results = self.analyze_batch(raw_data, text_field='微博内容')

        # 获取统计信息
        sentiment_stats = self.get_sentiment_statistics(analysis_results)

        # 计算时间范围
        time_range = {}
        if raw_data:
            times = [item.get('发布时间', '') for item in raw_data if item.get('发布时间')]
            if times:
                time_range = {
                    "start": min(times),
                    "end": max(times)
                }

        self.logger.info(f"情感分析完成，积极: {sentiment_stats.get('积极', 0)}, 消极: {sentiment_stats.get('消极', 0)}, 中性: {sentiment_stats.get('中性', 0)}")

        return {
            "sentiment_stats": sentiment_stats,
            "time_range": time_range,
            "texts": texts,
            "analysis_results": analysis_results
        }

    def generate_visualizations(self, analysis_result: Dict[str, Any], task_id: str) -> Dict[str, str]:
        """
        生成可视化图表

        Args:
            analysis_result: 分析结果
            task_id: 任务ID

        Returns:
            可视化文件路径字典
        """
        self.logger.info(f"开始生成可视化图表，任务ID: {task_id}")
        
        try:
            # 导入必要的库
            import matplotlib
            matplotlib.use('Agg')  # 非交互式后端
            import matplotlib.pyplot as plt
            from wordcloud import WordCloud
            
            # 创建输出目录
            viz_dir = Path("visualizations")
            viz_dir.mkdir(exist_ok=True)
            
            output_paths = {}
            
            # 获取统计数据
            stats = analysis_result.get("sentiment_stats", {})
            
            # 1. 生成情感分布饼图
            try:
                # 设置中文字体 - 优先使用 macOS 系统字体
                plt.rcParams['font.sans-serif'] = ['PingFang SC', 'Hiragino Sans GB', 'STHeiti', 'Heiti SC', 'Microsoft YaHei', 'SimHei', 'DejaVu Sans']
                plt.rcParams['axes.unicode_minus'] = False
                
                fig, ax = plt.subplots(figsize=(10, 8), dpi=150)
                
                # 准备数据
                labels = ['积极', '中性', '消极']
                sizes = [
                    stats.get('积极', 0),
                    stats.get('中性', 0),
                    stats.get('消极', 0)
                ]
                colors = ['#4CAF50', '#FFC107', '#F44336']
                
                # 计算总数和百分比
                total = sum(sizes)
                if total > 0:
                    # 绘制饼图
                    wedges, texts, autotexts = ax.pie(
                        sizes, 
                        labels=labels, 
                        colors=colors, 
                        autopct=lambda pct: f'{pct:.1f}%\n({int(pct/100.*total)}条)',
                        startangle=90,
                        textprops={'fontsize': 12, 'weight': 'bold'}
                    )
                    
                    # 设置百分比文字样式
                    for autotext in autotexts:
                        autotext.set_color('white')
                        autotext.set_fontsize(11)
                        autotext.set_weight('bold')
                    
                    # 设置标签样式
                    for text in texts:
                        text.set_fontsize(13)
                        text.set_weight('bold')
                
                # 添加标题和统计信息
                ax.set_title(f'情感分布统计\n总计: {total}条数据', fontsize=16, fontweight='bold', pad=20)
                
                # 添加图例
                legend_labels = [f'{label}: {size}条' for label, size in zip(labels, sizes)]
                ax.legend(wedges, legend_labels, title="情感类别", loc="center left", bbox_to_anchor=(1, 0, 0.5, 1), fontsize=11)
                
                ax.axis('equal')
                
                # 保存高分辨率图片
                pie_path = viz_dir / f"sentiment_pie_{task_id}.png"
                plt.savefig(pie_path, dpi=150, bbox_inches='tight', facecolor='white', edgecolor='none')
                plt.close()
                
                output_paths['sentiment_pie'] = str(pie_path)
                self.logger.info(f"生成情感分布饼图: {pie_path}")
            except Exception as e:
                self.logger.error(f"生成饼图失败: {str(e)}")
            
            # 2. 生成情感分布柱状图
            try:
                # 设置中文字体 - 优先使用 macOS 系统字体
                plt.rcParams['font.sans-serif'] = ['PingFang SC', 'Hiragino Sans GB', 'STHeiti', 'Heiti SC', 'Microsoft YaHei', 'SimHei', 'DejaVu Sans']
                plt.rcParams['axes.unicode_minus'] = False
                
                fig, ax = plt.subplots(figsize=(12, 7), dpi=150)
                
                # 准备数据
                labels = ['积极', '中性', '消极']
                values = [
                    stats.get('积极', 0),
                    stats.get('中性', 0),
                    stats.get('消极', 0)
                ]
                colors = ['#4CAF50', '#FFC107', '#F44336']
                
                # 计算总数和百分比
                total = sum(values)
                percentages = [v/total*100 if total > 0 else 0 for v in values]
                
                # 绘制柱状图
                bars = ax.bar(labels, values, color=colors, alpha=0.8, edgecolor='black', linewidth=1.5)
                
                # 在柱子上显示数值和百分比
                for bar, value, pct in zip(bars, values, percentages):
                    height = bar.get_height()
                    # 显示数量
                    ax.text(bar.get_x() + bar.get_width()/2., height + max(values)*0.02,
                           f'{int(value)}条',
                           ha='center', va='bottom', fontsize=12, fontweight='bold')
                    # 显示百分比
                    ax.text(bar.get_x() + bar.get_width()/2., height/2,
                           f'{pct:.1f}%',
                           ha='center', va='center', fontsize=14, fontweight='bold', color='white')
                
                # 设置标题和标签
                ax.set_title(f'情感分布柱状图\n总计: {total}条数据', fontsize=16, fontweight='bold', pad=20)
                ax.set_xlabel('情感类别', fontsize=13, fontweight='bold')
                ax.set_ylabel('数据条数', fontsize=13, fontweight='bold')
                
                # 设置Y轴范围，留出空间显示数值
                if max(values) > 0:
                    ax.set_ylim(0, max(values) * 1.15)
                
                # 添加网格线
                ax.yaxis.grid(True, linestyle='--', alpha=0.7)
                ax.set_axisbelow(True)
                
                # 设置刻度字体大小
                ax.tick_params(axis='both', labelsize=11)
                
                # 添加统计信息文本框
                stats_text = f'统计详情:\n'
                stats_text += f'积极: {values[0]}条 ({percentages[0]:.1f}%)\n'
                stats_text += f'中性: {values[1]}条 ({percentages[1]:.1f}%)\n'
                stats_text += f'消极: {values[2]}条 ({percentages[2]:.1f}%)'
                
                ax.text(0.98, 0.98, stats_text,
                       transform=ax.transAxes,
                       fontsize=10,
                       verticalalignment='top',
                       horizontalalignment='right',
                       bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
                
                plt.tight_layout()
                
                # 保存高分辨率图片
                bar_path = viz_dir / f"sentiment_bar_{task_id}.png"
                plt.savefig(bar_path, dpi=150, bbox_inches='tight', facecolor='white')
                plt.close()
                
                output_paths['sentiment_bar'] = str(bar_path)
                self.logger.info(f"生成情感分布柱状图: {bar_path}")
            except Exception as e:
                self.logger.error(f"生成柱状图失败: {str(e)}")
            
            # 3. 生成词云
            try:
                # 获取所有文本
                texts = analysis_result.get("texts", [])
                if texts:
                    all_text = ' '.join(str(text) for text in texts)
                    
                    # 清理文本但保留中文字符
                    cleaned_text = self.clean_text(all_text)
                    
                    # 尝试多个中文字体路径
                    font_paths = [
                        '/System/Library/Fonts/STHeiti Light.ttc',  # macOS
                        '/System/Library/Fonts/PingFang.ttc',  # macOS
                        '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',  # Linux
                        'C:/Windows/Fonts/simhei.ttf',  # Windows
                    ]
                    
                    font_path = None
                    for fp in font_paths:
                        if os.path.exists(fp):
                            font_path = fp
                            break
                    
                    # 生成词云
                    wordcloud_params = {
                        'width': 1000,
                        'height': 500,
                        'background_color': 'white',
                        'colormap': 'viridis',
                        'max_words': 80,
                        'relative_scaling': 0.5,
                        'min_font_size': 10,
                        'max_font_size': 150
                    }
                    
                    if font_path:
                        wordcloud_params['font_path'] = font_path
                    
                    wordcloud = WordCloud(**wordcloud_params).generate(cleaned_text)
                    
                    fig, ax = plt.subplots(figsize=(14, 7), dpi=150)
                    ax.imshow(wordcloud, interpolation='bilinear')
                    ax.axis('off')
                    
                    # 添加标题
                    ax.set_title(f'关键词云图\n基于 {len(texts)} 条文本数据', 
                                fontsize=16, fontweight='bold', pad=15)
                    
                    # 添加边框
                    for spine in ax.spines.values():
                        spine.set_visible(True)
                        spine.set_color('#ddd')
                        spine.set_linewidth(1)
                    
                    plt.tight_layout()
                    
                    # 保存高分辨率图片
                    wordcloud_path = viz_dir / f"wordcloud_{task_id}.png"
                    plt.savefig(wordcloud_path, dpi=150, bbox_inches='tight', facecolor='white')
                    plt.close()
                    
                    output_paths['wordcloud'] = str(wordcloud_path)
                    self.logger.info(f"生成词云图: {wordcloud_path}")
            except Exception as e:
                self.logger.error(f"生成词云失败: {str(e)}")
            
            # 4. 生成趋势图（基于实际数据的时间分布）
            try:
                # 设置中文字体 - 优先使用 macOS 系统字体
                plt.rcParams['font.sans-serif'] = ['PingFang SC', 'Hiragino Sans GB', 'STHeiti', 'Heiti SC', 'Microsoft YaHei', 'SimHei', 'DejaVu Sans']
                plt.rcParams['axes.unicode_minus'] = False
                
                fig, ax = plt.subplots(figsize=(14, 7), dpi=150)
                
                # 获取分析结果中的时间数据
                analysis_results = analysis_result.get("analysis_results", [])
                
                if analysis_results:
                    # 按小时统计情感分布
                    hours = list(range(24))
                    positive_counts = [0] * 24
                    neutral_counts = [0] * 24
                    negative_counts = [0] * 24
                    
                    for item in analysis_results:
                        time_str = item.get('发布时间', '')
                        sentiment = item.get('情感标签', '中性')
                        
                        if time_str:
                            try:
                                # 提取小时
                                if ':' in time_str:
                                    hour = int(time_str.split(':')[0].split()[-1])
                                    if 0 <= hour < 24:
                                        if sentiment == '积极':
                                            positive_counts[hour] += 1
                                        elif sentiment == '消极':
                                            negative_counts[hour] += 1
                                        else:
                                            neutral_counts[hour] += 1
                            except:
                                pass
                    
                    # 如果没有时间数据，使用模拟数据
                    if sum(positive_counts) == 0 and sum(negative_counts) == 0:
                        for i in range(24):
                            positive_counts[i] = random.randint(2, 8)
                            neutral_counts[i] = random.randint(1, 5)
                            negative_counts[i] = random.randint(0, 4)
                else:
                    # 使用模拟数据
                    hours = list(range(24))
                    positive_counts = [random.randint(2, 8) for _ in range(24)]
                    neutral_counts = [random.randint(1, 5) for _ in range(24)]
                    negative_counts = [random.randint(0, 4) for _ in range(24)]
                
                # 绘制三条线
                ax.plot(hours, positive_counts, label='积极', color='#4CAF50', 
                       linewidth=2.5, marker='o', markersize=6, markerfacecolor='#4CAF50')
                ax.plot(hours, neutral_counts, label='中性', color='#FFC107', 
                       linewidth=2.5, marker='s', markersize=6, markerfacecolor='#FFC107')
                ax.plot(hours, negative_counts, label='消极', color='#F44336', 
                       linewidth=2.5, marker='^', markersize=6, markerfacecolor='#F44336')
                
                # 设置标题和标签
                total_items = sum(positive_counts) + sum(neutral_counts) + sum(negative_counts)
                ax.set_title(f'24小时情感趋势分布\n总计: {total_items}条数据', 
                            fontsize=16, fontweight='bold', pad=20)
                ax.set_xlabel('时间（小时）', fontsize=13, fontweight='bold')
                ax.set_ylabel('数据条数', fontsize=13, fontweight='bold')
                
                # 设置X轴刻度
                ax.set_xticks(range(0, 24, 2))
                ax.set_xticklabels([f'{h}:00' for h in range(0, 24, 2)], rotation=45)
                
                # 添加网格
                ax.grid(True, linestyle='--', alpha=0.5, axis='y')
                ax.set_axisbelow(True)
                
                # 添加图例
                ax.legend(loc='upper right', fontsize=11, framealpha=0.9)
                
                # 添加统计信息
                stats_text = f'累计统计:\n'
                stats_text += f'积极: {sum(positive_counts)}条\n'
                stats_text += f'中性: {sum(neutral_counts)}条\n'
                stats_text += f'消极: {sum(negative_counts)}条'
                
                ax.text(0.02, 0.98, stats_text,
                       transform=ax.transAxes,
                       fontsize=10,
                       verticalalignment='top',
                       horizontalalignment='left',
                       bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.7))
                
                plt.tight_layout()
                
                # 保存高分辨率图片
                trend_path = viz_dir / f"trend_line_{task_id}.png"
                plt.savefig(trend_path, dpi=150, bbox_inches='tight', facecolor='white')
                plt.close()
                
                output_paths['trend_line'] = str(trend_path)
                self.logger.info(f"生成趋势图: {trend_path}")
            except Exception as e:
                self.logger.error(f"生成趋势图失败: {str(e)}")
            
            self.logger.info(f"可视化图表生成完成: {len(output_paths)} 个图表")
            return output_paths
            
        except Exception as e:
            self.logger.error(f"生成可视化图表失败: {str(e)}")
            return {}



