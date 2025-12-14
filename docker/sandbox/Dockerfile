# 代码沙箱Docker镜像 / Code Sandbox Docker Image
# 用于安全隔离执行用户策略代码 / For secure isolated execution of user strategy code

FROM python:3.10-slim

LABEL maintainer="Quant Platform Team"
LABEL description="Secure sandbox for executing user strategy code"

# 设置环境变量 / Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONHASHSEED=random \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# 创建非root用户 / Create non-root user
RUN groupadd -r sandbox && useradd -r -g sandbox sandbox

# 安装基础依赖 / Install base dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# 安装允许的Python库 / Install allowed Python libraries
RUN pip install --no-cache-dir \
    numpy==1.26.4 \
    pandas==2.2.0 \
    scipy==1.12.0 \
    scikit-learn==1.4.0 \
    statsmodels==0.14.1

# 创建工作目录 / Create working directory
WORKDIR /sandbox
RUN chown sandbox:sandbox /sandbox

# 切换到非root用户 / Switch to non-root user
USER sandbox

# 设置资源限制 / Set resource limits
# 注意: 实际限制通过docker run参数设置
# Note: Actual limits are set via docker run parameters

# 默认命令 / Default command
CMD ["python", "-c", "print('Sandbox ready')"]
