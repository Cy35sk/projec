// ========================================
// 情感舆论分析系统 - 前端主逻辑
// ========================================

class SentimentAnalysisApp {
    constructor() {
        this.apiBaseUrl = 'http://localhost:8000';
        this.currentTaskId = null;
        this.checkInterval = null;
        this.analysisResults = null;
        
        this.init();
    }

    init() {
        this.bindEvents();
        this.loadHistory();
        this.showNotification('系统初始化完成', 'success');
    }

    bindEvents() {
        // 导航切换
        document.querySelectorAll('.nav-link').forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                const page = e.target.dataset.page || e.target.closest('.nav-link').dataset.page;
                this.switchPage(page);
            });
        });

        // 开始分析按钮
        const startBtn = document.getElementById('start-analysis');
        if (startBtn) {
            startBtn.addEventListener('click', () => this.startAnalysis());
        }

        // 导出数据按钮
        const exportBtn = document.getElementById('export-data');
        if (exportBtn) {
            exportBtn.addEventListener('click', () => this.exportData());
        }

        // 回车键提交
        const keywordInput = document.getElementById('keyword');
        if (keywordInput) {
            keywordInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter') {
                    this.startAnalysis();
                }
            });
        }
    }

    switchPage(pageName) {
        // 更新导航栏状态
        document.querySelectorAll('.nav-link').forEach(link => {
            link.classList.remove('active');
        });
        document.querySelector(`[data-page="${pageName}"]`).classList.add('active');

        // 切换页面显示
        document.querySelectorAll('.page').forEach(page => {
            page.classList.remove('active');
        });
        document.getElementById(`${pageName}-page`).classList.add('active');

        // 如果是历史记录页面，加载历史数据
        if (pageName === 'history') {
            this.loadHistory();
        }
    }

    async startAnalysis() {
        const keyword = document.getElementById('keyword').value.trim();
        const analysisType = document.getElementById('analysis-type').value;
        const maxCount = parseInt(document.getElementById('max-count').value);

        // 验证输入
        if (!keyword) {
            this.showNotification('请输入要分析的关键词', 'warning');
            document.getElementById('keyword').focus();
            return;
        }

        // 检查关键词长度
        if (keyword.length < 2) {
            this.showNotification('关键词至少需要2个字符', 'warning');
            return;
        }

        // 禁用按钮，防止重复提交
        const startBtn = document.getElementById('start-analysis');
        startBtn.disabled = true;
        startBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 分析中...';

        try {
            this.showLoading(true);
            this.updateLoadingText('正在创建分析任务...', 10);

            // 调用API开始分析
            const response = await fetch(`${this.apiBaseUrl}/api/v1/analyze`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    keyword,
                    analysis_type: analysisType,
                    max_count: maxCount
                })
            });

            if (!response.ok) {
                throw new Error(`HTTP错误: ${response.status}`);
            }

            const taskData = await response.json();
            this.currentTaskId = taskData.task_id;

            this.showNotification(`任务创建成功: ${taskData.keyword}`, 'success');
            this.updateLoadingText('任务已创建，正在处理中...', 30);

            // 开始轮询任务状态
            this.startTaskPolling();

        } catch (error) {
            console.error('开始分析失败:', error);
            this.showNotification(`分析失败: ${error.message}`, 'error');
            this.showLoading(false);
            
            // 恢复按钮状态
            startBtn.disabled = false;
            startBtn.innerHTML = '<i class="fas fa-rocket"></i> 开始情感分析';
        }
    }

    startTaskPolling() {
        // 清除之前的定时器
        if (this.checkInterval) {
            clearInterval(this.checkInterval);
        }

        let checkCount = 0;
        const maxChecks = 60; // 最多检查60次（约2分钟）

        this.checkInterval = setInterval(async () => {
            checkCount++;
            
            try {
                const taskStatus = await this.checkTaskStatus(this.currentTaskId);
                
                if (taskStatus.status === 'completed') {
                    // 任务完成，显示结果
                    clearInterval(this.checkInterval);
                    this.showResults(taskStatus);
                    this.showLoading(false);
                    
                    // 恢复按钮状态
                    const startBtn = document.getElementById('start-analysis');
                    startBtn.disabled = false;
                    startBtn.innerHTML = '<i class="fas fa-rocket"></i> 开始情感分析';
                    
                    // 重置进度
                    this.updateProgress(100);
                } else if (taskStatus.status === 'failed') {
                    // 任务失败
                    clearInterval(this.checkInterval);
                    this.showLoading(false);
                    this.showNotification(`分析失败: ${taskStatus.error_message || '未知错误'}`, 'error');
                    
                    // 恢复按钮状态
                    const startBtn = document.getElementById('start-analysis');
                    startBtn.disabled = false;
                    startBtn.innerHTML = '<i class="fas fa-rocket"></i> 开始情感分析';
                } else {
                    // 任务进行中，更新进度
                    const progress = Math.min(30 + checkCount * 10, 90);
                    this.updateProgress(progress);
                    
                    const statusTexts = [
                        '正在抓取数据...',
                        '正在清理数据...',
                        '正在分析情感...',
                        '正在生成统计...',
                        '正在生成图表...'
                    ];
                    
                    const textIndex = Math.floor(checkCount / 10) % statusTexts.length;
                    this.updateLoadingText(statusTexts[textIndex], progress);
                }
                
                if (checkCount >= maxChecks) {
                    clearInterval(this.checkInterval);
                    this.showNotification('分析超时，请稍后重试', 'warning');
                    this.showLoading(false);
                    
                    // 恢复按钮状态
                    const startBtn = document.getElementById('start-analysis');
                    startBtn.disabled = false;
                    startBtn.innerHTML = '<i class="fas fa-rocket"></i> 开始情感分析';
                }

            } catch (error) {
                console.error('检查任务状态失败:', error);
                clearInterval(this.checkInterval);
                this.showLoading(false);
                this.showNotification('检查任务状态失败', 'error');
                
                // 恢复按钮状态
                const startBtn = document.getElementById('start-analysis');
                startBtn.disabled = false;
                startBtn.innerHTML = '<i class="fas fa-rocket"></i> 开始情感分析';
            }
        }, 2000); // 每2秒检查一次
    }

    async checkTaskStatus(taskId) {
        const response = await fetch(`${this.apiBaseUrl}/api/v1/task/${taskId}`);
        
        if (!response.ok) {
            throw new Error(`HTTP错误: ${response.status}`);
        }

        return await response.json();
    }

    showResults(taskData) {
        if (!taskData.result) {
            this.showNotification('没有分析结果数据', 'warning');
            return;
        }

        this.analysisResults = taskData;

        // 更新统计卡片
        const stats = taskData.result.sentiment_stats;
        document.getElementById('positive-percent').textContent = `${stats.积极比例}%`;
        document.getElementById('neutral-percent').textContent = `${stats.中性比例}%`;
        document.getElementById('negative-percent').textContent = `${stats.消极比例}%`;
        document.getElementById('total-count').textContent = stats.总数量;

        // 显示图表（这里使用占位符，实际项目中可以使用Chart.js等库）
        this.generateCharts(taskData.result);

        // 加载详细数据
        this.loadDetailedData();

        // 显示结果区域
        document.getElementById('result-section').classList.remove('hidden');

        this.showNotification('分析完成！', 'success');
    }

    generateCharts(result) {
        const stats = result.sentiment_stats;
        const visualizations = result.visualizations || {};
        
        // 使用后端生成的图表图片
        const pieChart = document.getElementById('pie-chart');
        const barChart = document.getElementById('bar-chart');
        const wordcloudChart = document.getElementById('wordcloud-chart');
        const trendChart = document.getElementById('trend-chart');
        
        // 通用图片样式
        const imgStyle = 'max-width: 100%; height: auto; max-height: 400px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1);';
        
        // 1. 饼图 - 显示后端生成的图片
        if (visualizations.sentiment_pie) {
            pieChart.innerHTML = `
                <div style="text-align: center; padding: 10px;">
                    <img src="${this.apiBaseUrl}/${visualizations.sentiment_pie}" 
                         style="${imgStyle}"
                         alt="情感分布饼图"
                         onerror="this.parentElement.innerHTML='<div class=\\'chart-error\\'>饼图加载失败</div>'">
                    <div style="margin-top: 10px; color: #666; font-size: 0.9rem;">
                        <span style="display: inline-block; margin: 0 10px;">
                            <span style="display: inline-block; width: 12px; height: 12px; background: #4CAF50; border-radius: 2px; margin-right: 5px;"></span>
                            积极: ${stats.积极 || 0}条 (${stats.积极比例 || 0}%)
                        </span>
                        <span style="display: inline-block; margin: 0 10px;">
                            <span style="display: inline-block; width: 12px; height: 12px; background: #FFC107; border-radius: 2px; margin-right: 5px;"></span>
                            中性: ${stats.中性 || 0}条 (${stats.中性比例 || 0}%)
                        </span>
                        <span style="display: inline-block; margin: 0 10px;">
                            <span style="display: inline-block; width: 12px; height: 12px; background: #F44336; border-radius: 2px; margin-right: 5px;"></span>
                            消极: ${stats.消极 || 0}条 (${stats.消极比例 || 0}%)
                        </span>
                    </div>
                </div>
            `;
        } else {
            pieChart.innerHTML = this.getChartPlaceholder('饼图', 'fa-chart-pie');
        }
        
        // 2. 柱状图 - 显示后端生成的图片
        if (visualizations.sentiment_bar) {
            barChart.innerHTML = `
                <div style="text-align: center; padding: 10px;">
                    <img src="${this.apiBaseUrl}/${visualizations.sentiment_bar}" 
                         style="${imgStyle}"
                         alt="情感分布柱状图"
                         onerror="this.parentElement.innerHTML='<div class=\\'chart-error\\'>柱状图加载失败</div>'">
                    <div style="margin-top: 10px; color: #666; font-size: 0.9rem;">
                        总计: ${stats.总数量 || 0}条数据 | 平均情感得分: ${stats.平均情感得分 || 0}
                    </div>
                </div>
            `;
        } else {
            barChart.innerHTML = this.getChartPlaceholder('柱状图', 'fa-chart-bar');
        }
        
        // 3. 词云图 - 显示后端生成的图片
        if (visualizations.wordcloud) {
            wordcloudChart.innerHTML = `
                <div style="text-align: center; padding: 10px;">
                    <img src="${this.apiBaseUrl}/${visualizations.wordcloud}" 
                         style="${imgStyle}"
                         alt="词云图"
                         onerror="this.parentElement.innerHTML='<div class=\\'chart-error\\'>词云图加载失败</div>'">
                    <div style="margin-top: 10px; color: #666; font-size: 0.9rem;">
                        基于 ${stats.总数量 || 0} 条文本数据生成的关键词云
                    </div>
                </div>
            `;
        } else {
            wordcloudChart.innerHTML = this.getChartPlaceholder('词云图', 'fa-cloud');
        }
        
        // 4. 趋势图 - 显示后端生成的图片
        if (visualizations.trend_line) {
            trendChart.innerHTML = `
                <div style="text-align: center; padding: 10px;">
                    <img src="${this.apiBaseUrl}/${visualizations.trend_line}" 
                         style="${imgStyle}"
                         alt="情感趋势图"
                         onerror="this.parentElement.innerHTML='<div class=\\'chart-error\\'>趋势图加载失败</div>'">
                    <div style="margin-top: 10px; color: #666; font-size: 0.9rem;">
                        24小时情感变化趋势 | 积极: ${stats.积极 || 0} | 中性: ${stats.中性 || 0} | 消极: ${stats.消极 || 0}
                    </div>
                </div>
            `;
        } else {
            trendChart.innerHTML = this.getChartPlaceholder('趋势图', 'fa-chart-line');
        }
    }
    
    // 获取图表占位符HTML
    getChartPlaceholder(title, icon) {
        return `
            <div class="chart-placeholder" style="min-height: 300px; display: flex; align-items: center; justify-content: center; background: #f8f9fa; border-radius: 8px;">
                <div class="text-center">
                    <i class="fas ${icon}" style="font-size: 3rem; color: #ddd; margin-bottom: 15px;"></i>
                    <p style="color: #999;">${title}生成中...</p>
                </div>
            </div>
        `;
    }

    loadDetailedData() {
        const tableBody = document.getElementById('table-body');
        
        // 使用真实的分析结果数据
        if (!this.analysisResults || !this.analysisResults.result || !this.analysisResults.result.analysis_results) {
            tableBody.innerHTML = '<tr><td colspan="7" class="no-data">暂无数据</td></tr>';
            return;
        }
        
        const analysisResults = this.analysisResults.result.analysis_results;
        
        tableBody.innerHTML = analysisResults.map((row, index) => {
            const sentiment = row['情感标签'] || '中性';
            const score = row['情感得分'] || 0;
            const confidence = row['置信度'] || 0;
            const user = row['用户昵称'] || '未知用户';
            const content = row['微博内容'] || '';
            const time = row['发布时间'] || '';
            
            // 截断内容显示
            const displayContent = content.length > 30 ? content.substring(0, 30) + '...' : content;
            
            return `
            <tr>
                <td>${index + 1}</td>
                <td>${user}</td>
                <td class="content-cell" title="${content.replace(/"/g, '&quot;')}">${displayContent}</td>
                <td>${time}</td>
                <td>
                    <span class="badge ${this.getSentimentBadgeClass(sentiment)}">
                        ${sentiment}
                    </span>
                </td>
                <td>${score.toFixed(4)}</td>
                <td>
                    <button class="btn-view" onclick="app.viewDetail(${index})">
                        <i class="fas fa-eye"></i> 查看
                    </button>
                </td>
            </tr>
        `}).join('');
    }

    viewDetail(index) {
        if (!this.analysisResults || !this.analysisResults.result || !this.analysisResults.result.analysis_results) {
            this.showNotification('无法加载详情', 'error');
            return;
        }
        
        const row = this.analysisResults.result.analysis_results[index];
        if (!row) {
            this.showNotification('数据不存在', 'error');
            return;
        }
        
        // 填充弹窗数据
        document.getElementById('modal-user').textContent = row['用户昵称'] || '未知用户';
        document.getElementById('modal-time').textContent = row['发布时间'] || '-';
        document.getElementById('modal-score').textContent = (row['情感得分'] || 0).toFixed(4);
        document.getElementById('modal-confidence').textContent = (row['置信度'] || 0).toFixed(4);
        document.getElementById('modal-forward').textContent = row['转发数'] || 0;
        document.getElementById('modal-comment').textContent = row['评论数'] || 0;
        document.getElementById('modal-like').textContent = row['点赞数'] || 0;
        document.getElementById('modal-content').textContent = row['微博内容'] || '-';
        
        // 设置情感标签样式
        const sentiment = row['情感标签'] || '中性';
        const sentimentEl = document.getElementById('modal-sentiment');
        sentimentEl.innerHTML = `<span class="sentiment-badge ${sentiment === '积极' ? 'positive' : sentiment === '消极' ? 'negative' : 'neutral'}">${sentiment}</span>`;
        
        // 设置链接
        const linkEl = document.getElementById('modal-link');
        const weiboLink = row['微博链接'] || '#';
        linkEl.href = weiboLink;
        linkEl.style.display = weiboLink !== '#' ? 'inline-flex' : 'none';
        
        // 显示弹窗
        document.getElementById('detail-modal').classList.remove('hidden');
        document.body.style.overflow = 'hidden';
    }

    closeDetailModal() {
        document.getElementById('detail-modal').classList.add('hidden');
        document.body.style.overflow = '';
    }

    getSentimentBadgeClass(sentiment) {
        const classes = {
            '积极': 'bg-success',
            '中性': 'bg-warning',
            '消极': 'bg-danger'
        };
        return classes[sentiment] || 'bg-info';
    }

    getGradientCSS(type) {
        const gradients = {
            'primary': 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
            'secondary': 'linear-gradient(135deg, #f093fb 0%, #f5576c 100%)',
            'success': 'linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)',
            'warning': 'linear-gradient(135deg, #fa709a 0%, #fee140 100%)',
            'danger': 'linear-gradient(135deg, #ff0844 0%, #ffb199 100%)'
        };
        return gradients[type] || gradients['primary'];
    }

    showLoading(show) {
        const loadingSection = document.getElementById('loading-section');
        const resultSection = document.getElementById('result-section');

        if (show) {
            loadingSection.classList.remove('hidden');
            resultSection.classList.add('hidden');
        } else {
            loadingSection.classList.add('hidden');
        }
    }

    updateLoadingText(text, progress) {
        const loadingText = document.getElementById('loading-text');
        if (loadingText) {
            loadingText.textContent = text;
        }
        this.updateProgress(progress);
    }

    updateProgress(percentage) {
        const progressFill = document.getElementById('progress-fill');
        const progressText = document.getElementById('progress-text');
        
        if (progressFill) {
            progressFill.style.width = `${percentage}%`;
        }
        if (progressText) {
            progressText.textContent = `${percentage}%`;
        }
    }

    async loadHistory() {
        try {
            const response = await fetch(`${this.apiBaseUrl}/api/v1/tasks?limit=20`);
            
            if (!response.ok) {
                throw new Error(`HTTP错误: ${response.status}`);
            }

            const historyData = await response.json();
            this.displayHistory(historyData.tasks || []);

        } catch (error) {
            console.error('加载历史记录失败:', error);
            // 显示空状态
            this.displayHistory([]);
        }
    }

    displayHistory(tasks) {
        const historyList = document.getElementById('history-list');
        
        if (!tasks || tasks.length === 0) {
            historyList.innerHTML = `
                <div class="empty-state">
                    <i class="fas fa-inbox"></i>
                    <p>暂无历史记录</p>
                </div>
            `;
            return;
        }

        const statusBadgeClass = (status) => {
            const classes = {
                'completed': 'bg-success',
                'running': 'bg-info',
                'pending': 'bg-warning',
                'failed': 'bg-danger'
            };
            return classes[status] || 'bg-info';
        };

        const statusText = (status) => {
            const texts = {
                'completed': '已完成',
                'running': '进行中',
                'pending': '等待中',
                'failed': '失败'
            };
            return texts[status] || status;
        };

        historyList.innerHTML = tasks.map(task => `
            <div class="history-item" style="
                background: white;
                border-radius: 12px;
                padding: 20px;
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
                transition: all 0.3s;
                cursor: pointer;
            " onclick="app.viewHistoryTask('${task.task_id}')">
                <div style="display: flex; justify-content: space-between; align-items: start; margin-bottom: 15px;">
                    <div>
                        <h4 style="margin: 0 0 5px 0; color: #333;">${task.keyword}</h4>
                        <span class="badge ${statusBadgeClass(task.status)}" style="
                            padding: 4px 12px;
                            border-radius: 20px;
                            font-size: 0.85rem;
                            font-weight: 500;
                        ">${statusText(task.status)}</span>
                    </div>
                    <div style="text-align: right; color: #666; font-size: 0.9rem;">
                        <div>${new Date(task.created_at).toLocaleString('zh-CN')}</div>
                        ${task.results_count ? `<div style="margin-top: 5px;">数据量: ${task.results_count}条</div>` : ''}
                    </div>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: center; color: #666; font-size: 0.9rem;">
                    <span>类型: ${task.analysis_type}</span>
                    <i class="fas fa-chevron-right" style="color: #667eea;"></i>
                </div>
            </div>
        `).join('');
    }

    viewHistoryTask(taskId) {
        this.showNotification('正在加载任务详情...', 'info');
        // 这里可以跳转到分析页面并加载对应任务的数据
        this.switchPage('analyze');
        // 实际项目中应该调用API加载该任务的详细结果
    }

    exportData() {
        if (!this.analysisResults) {
            this.showNotification('没有可导出的数据', 'warning');
            return;
        }

        try {
            const stats = this.analysisResults.result.sentiment_stats;
            const keyword = this.analysisResults.keyword;
            const timestamp = new Date().toLocaleString('zh-CN');

            const exportContent = `
情感舆论分析报告
================

关键词: ${keyword}
生成时间: ${timestamp}

统计摘要:
- 总数据量: ${stats.总数量}条
- 积极情感: ${stats.积极}条 (${stats.积极比例}%)
- 中性情感: ${stats.中性}条 (${stats.中性比例}%)
- 消极情感: ${stats.消极}条 (${stats.消极比例}%)
- 平均情感得分: ${stats.平均情感得分}

任务信息:
- 任务ID: ${this.analysisResults.task_id}
- 分析类型: ${this.analysisResults.analysis_type}
- 状态: ${this.analysisResults.status}

---
生成时间: ${timestamp}
            `.trim();

            const blob = new Blob([exportContent], { type: 'text/plain;charset=utf-8' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `情感分析报告_${keyword}_${Date.now()}.txt`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            URL.revokeObjectURL(url);

            this.showNotification('数据导出成功', 'success');
        } catch (error) {
            console.error('导出数据失败:', error);
            this.showNotification('导出数据失败', 'error');
        }
    }

    showNotification(message, type = 'info') {
        // 创建通知元素
        const notification = document.createElement('div');
        notification.className = `notification ${type}`;
        notification.innerHTML = `
            <i class="fas ${this.getNotificationIcon(type)}"></i>
            <span>${message}</span>
        `;

        // 设置样式
        Object.assign(notification.style, {
            position: 'fixed',
            top: '20px',
            right: '20px',
            background: 'white',
            color: '#333',
            padding: '15px 20px',
            borderRadius: '8px',
            boxShadow: '0 4px 12px rgba(0,0,0,0.15)',
            zIndex: '10000',
            display: 'flex',
            alignItems: 'center',
            gap: '10px',
            maxWidth: '400px',
            transform: 'translateX(100%)',
            transition: 'transform 0.3s ease',
            borderLeft: `4px solid ${this.getNotificationColor(type)}`
        });

        document.body.appendChild(notification);

        // 显示动画
        setTimeout(() => {
            notification.style.transform = 'translateX(0)';
        }, 100);

        // 自动隐藏
        setTimeout(() => {
            notification.style.transform = 'translateX(100%)';
            setTimeout(() => {
                document.body.removeChild(notification);
            }, 300);
        }, 3000);
    }

    getNotificationIcon(type) {
        const icons = {
            'success': 'fa-check-circle',
            'error': 'fa-exclamation-circle',
            'warning': 'fa-exclamation-triangle',
            'info': 'fa-info-circle'
        };
        return icons[type] || 'fa-info-circle';
    }

    getNotificationColor(type) {
        const colors = {
            'success': '#4CAF50',
            'error': '#F44336',
            'warning': '#FFC107',
            'info': '#2196F3'
        };
        return colors[type] || '#2196F3';
    }
}

// 初始化应用
const app = new SentimentAnalysisApp();

// 添加一些CSS样式来美化通知
const style = document.createElement('style');
style.textContent = `
    .notification.success i { color: #4CAF50; }
    .notification.error i { color: #F44336; }
    .notification.warning i { color: #FFC107; }
    .notification.info i { color: #2196F3; }
`;
document.head.appendChild(style);
