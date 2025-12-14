# -*- coding: utf-8 -*-
"""
报告生成器
Report generator

生成回测结果的HTML和PDF报告
Generates HTML and PDF reports for backtest results
"""
from datetime import datetime
from typing import Optional

from src.ui.streamlit.models import BacktestResult


class ReportGenerator:
    """
    报告生成器
    Report generator
    """
    
    @staticmethod
    def generate_html_report(result: BacktestResult) -> str:
        """
        生成HTML报告
        Generate HTML report
        
        Args:
            result: 回测结果 / Backtest result
            
        Returns:
            str: HTML报告内容 / HTML report content
        """
        metrics = result.metrics
        config = result.config
        
        # 构建HTML / Build HTML
        html_parts = [
            "<!DOCTYPE html>",
            "<html lang='zh-CN'>",
            "<head>",
            "  <meta charset='UTF-8'>",
            "  <meta name='viewport' content='width=device-width, initial-scale=1.0'>",
            f"  <title>回测报告 - {result.backtest_id}</title>",
            "  <style>",
            "    body { font-family: Arial, sans-serif; margin: 20px; }",
            "    .header { background: #1f77b4; color: white; padding: 20px; }",
            "    .section { margin: 20px 0; padding: 15px; border: 1px solid #ddd; }",
            "    .metrics-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 15px; }",
            "    .metric-card { background: #f5f5f5; padding: 15px; text-align: center; }",
            "    .metric-value { font-size: 24px; font-weight: bold; color: #1f77b4; }",
            "    .metric-label { color: #666; margin-top: 5px; }",
            "    table { width: 100%; border-collapse: collapse; }",
            "    th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }",
            "    th { background: #f5f5f5; }",
            "    .positive { color: green; }",
            "    .negative { color: red; }",
            "  </style>",
            "</head>",
            "<body>",
        ]
        
        # 报告头部 / Report header
        html_parts.extend([
            "  <div class='header'>",
            f"    <h1>回测报告 / Backtest Report</h1>",
            f"    <p>回测ID / Backtest ID: {result.backtest_id}</p>",
            f"    <p>生成时间 / Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>",
            "  </div>",
        ])
        
        # 配置信息 / Configuration section
        html_parts.extend([
            "  <div class='section'>",
            "    <h2>回测配置 / Backtest Configuration</h2>",
            "    <table>",
            f"      <tr><td>策略ID / Strategy ID</td><td>{config.strategy_id}</td></tr>",
            f"      <tr><td>开始日期 / Start Date</td><td>{config.strategy_config.start_date.strftime('%Y-%m-%d')}</td></tr>",
            f"      <tr><td>结束日期 / End Date</td><td>{config.strategy_config.end_date.strftime('%Y-%m-%d')}</td></tr>",
            f"      <tr><td>初始资金 / Initial Capital</td><td>{config.strategy_config.initial_capital:,.2f}</td></tr>",
            f"      <tr><td>手续费率 / Commission Rate</td><td>{config.strategy_config.commission_rate:.4f}</td></tr>",
            "    </table>",
            "  </div>",
        ])
        
        # 绩效指标 / Performance metrics section
        if metrics:
            annual_return_class = "positive" if metrics.annual_return >= 0 else "negative"
            max_dd_class = "negative"
            
            html_parts.extend([
                "  <div class='section'>",
                "    <h2>绩效指标 / Performance Metrics</h2>",
                "    <div class='metrics-grid'>",
                f"      <div class='metric-card'>",
                f"        <div class='metric-value {annual_return_class}'>{metrics.annual_return:.2%}</div>",
                f"        <div class='metric-label'>年化收益率 / Annual Return</div>",
                f"      </div>",
                f"      <div class='metric-card'>",
                f"        <div class='metric-value'>{metrics.sharpe_ratio:.2f}</div>",
                f"        <div class='metric-label'>夏普比率 / Sharpe Ratio</div>",
                f"      </div>",
                f"      <div class='metric-card'>",
                f"        <div class='metric-value {max_dd_class}'>{metrics.max_drawdown:.2%}</div>",
                f"        <div class='metric-label'>最大回撤 / Max Drawdown</div>",
                f"      </div>",
                f"      <div class='metric-card'>",
                f"        <div class='metric-value'>{metrics.win_rate:.2%}</div>",
                f"        <div class='metric-label'>胜率 / Win Rate</div>",
                f"      </div>",
                f"      <div class='metric-card'>",
                f"        <div class='metric-value'>{metrics.total_trades}</div>",
                f"        <div class='metric-label'>总交易次数 / Total Trades</div>",
                f"      </div>",
                f"      <div class='metric-card'>",
                f"        <div class='metric-value'>{metrics.profit_factor:.2f}</div>",
                f"        <div class='metric-label'>盈亏比 / Profit Factor</div>",
                f"      </div>",
                "    </div>",
                "  </div>",
            ])
        
        # 图表占位 / Chart placeholder section
        html_parts.extend([
            "  <div class='section'>",
            "    <h2>资金曲线 / Equity Curve</h2>",
            "    <div id='equity-chart' style='height: 400px; background: #f9f9f9; display: flex; align-items: center; justify-content: center;'>",
            "      <p>图表数据请在应用中查看 / View chart data in application</p>",
            "    </div>",
            "  </div>",
        ])
        
        # 版本信息 / Version info section
        if result.version_info:
            html_parts.extend([
                "  <div class='section'>",
                "    <h2>版本信息 / Version Information</h2>",
                "    <table>",
                f"      <tr><td>Git Hash</td><td>{result.version_info.git_hash}</td></tr>",
                f"      <tr><td>数据版本 / Data Version</td><td>{result.version_info.data_version}</td></tr>",
                f"      <tr><td>模型版本 / Model Version</td><td>{result.version_info.model_version}</td></tr>",
                "    </table>",
                "  </div>",
            ])
        
        # 页脚 / Footer
        html_parts.extend([
            "  <div style='text-align: center; color: #999; margin-top: 40px;'>",
            "    <p>AI量化投资决策平台 / AI Quantitative Investment Platform</p>",
            "  </div>",
            "</body>",
            "</html>",
        ])
        
        return "\n".join(html_parts)
    
    @staticmethod
    def generate_pdf_report(result: BacktestResult) -> bytes:
        """
        生成PDF报告
        Generate PDF report
        
        使用weasyprint将HTML转换为PDF
        Uses weasyprint to convert HTML to PDF
        
        Args:
            result: 回测结果 / Backtest result
            
        Returns:
            bytes: PDF报告内容 / PDF report content
        """
        try:
            from weasyprint import HTML
            
            html_content = ReportGenerator.generate_html_report(result)
            pdf_bytes = HTML(string=html_content).write_pdf()
            return pdf_bytes
        except ImportError:
            # 如果weasyprint未安装，返回空字节
            # If weasyprint is not installed, return empty bytes
            raise ImportError(
                "weasyprint未安装，无法生成PDF报告 / "
                "weasyprint not installed, cannot generate PDF report"
            )
