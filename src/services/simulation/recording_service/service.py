"""
数据录制服务 / Data Recording Service

提供实时数据录制和回放功能
Provides real-time data recording and replay
"""
import asyncio
import logging
import os
import time
from datetime import datetime
from pathlib import Path
from typing import AsyncIterator, Dict, Any, List, Optional, Tuple
from uuid import UUID

from src.services.simulation.recording_service.models import (
    RecordingSession,
    RecordingConfig,
    RecordingStatus,
    RecordingType,
    RecordedQuote,
    RecordedSignal,
    RecordedOrder,
    ReplayConfig,
    ExportConfig,
    ExportFormat,
    ExportResult,
)

logger = logging.getLogger(__name__)


class RecordingService:
    """
    数据录制服务 / Data Recording Service
    
    录制实时行情、信号和订单数据
    Records real-time quotes, signals and orders
    
    Features:
        - 会话管理 / Session management
        - 行情录制(含延迟追踪) / Quote recording (with latency)
        - 信号和订单录制 / Signal and order recording
        - 数据回放 / Data replay
        - 导出(Parquet/CSV) / Export (Parquet/CSV)
        
    Example:
        >>> service = RecordingService()
        >>> session = await service.create_session(config)
        >>> await service.start_recording(session.session_id)
        >>> await service.record_quote(session.session_id, quote_data)
    """
    
    def __init__(
        self,
        storage_path: str = "data/recordings",
        kafka_consumer: Optional[Any] = None
    ):
        """
        初始化数据录制服务 / Initialize data recording service
        
        Args:
            storage_path: 存储路径 / Storage path
            kafka_consumer: Kafka消费者 / Kafka consumer
        """
        self._storage_path = Path(storage_path)
        self._kafka = kafka_consumer
        
        # 会话存储 / Session storage
        self._sessions: Dict[UUID, RecordingSession] = {}
        self._running_tasks: Dict[UUID, asyncio.Task] = {}
        
        # 数据缓冲 / Data buffers
        self._quote_buffers: Dict[UUID, List[RecordedQuote]] = {}
        self._signal_buffers: Dict[UUID, List[RecordedSignal]] = {}
        self._order_buffers: Dict[UUID, List[RecordedOrder]] = {}
        
        # 确保存储目录存在 / Ensure storage directory exists
        self._storage_path.mkdir(parents=True, exist_ok=True)
    
    async def create_session(
        self,
        config: RecordingConfig,
        user_id: Optional[UUID] = None
    ) -> RecordingSession:
        """
        创建录制会话 / Create recording session
        
        Args:
            config: 录制配置 / Recording configuration
            user_id: 用户ID / User ID
            
        Returns:
            RecordingSession: 创建的会话 / Created session
        """
        session = RecordingSession(
            config=config,
            status=RecordingStatus.PENDING,
            created_by=user_id,
        )
        
        self._sessions[session.session_id] = session
        self._quote_buffers[session.session_id] = []
        self._signal_buffers[session.session_id] = []
        self._order_buffers[session.session_id] = []
        
        # 创建会话存储目录 / Create session storage directory
        session_path = self._storage_path / str(session.session_id)
        session_path.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Created recording session {session.session_id}")
        
        return session
    
    async def start_recording(self, session_id: UUID) -> RecordingSession:
        """
        开始录制 / Start recording
        
        Args:
            session_id: 会话ID / Session ID
            
        Returns:
            RecordingSession: 更新后的会话 / Updated session
        """
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        if session.status == RecordingStatus.RECORDING:
            raise ValueError(f"Session {session_id} is already recording")
        
        session.status = RecordingStatus.RECORDING
        session.started_at = datetime.utcnow()
        
        # 启动数据消费任务 / Start data consumption task
        if self._kafka:
            task = asyncio.create_task(self._consume_data(session))
            self._running_tasks[session_id] = task
        
        # 启动定期刷新任务 / Start periodic flush task
        flush_task = asyncio.create_task(self._periodic_flush(session))
        self._running_tasks[f"{session_id}_flush"] = flush_task
        
        logger.info(f"Started recording session {session_id}")
        
        return session
    
    async def _consume_data(self, session: RecordingSession) -> None:
        """
        消费数据 / Consume data
        
        Args:
            session: 录制会话 / Recording session
        """
        try:
            config = session.config
            
            async for message in self._kafka.consume(config.symbols):
                if session.status != RecordingStatus.RECORDING:
                    break
                
                # 根据消息类型录制 / Record based on message type
                msg_type = message.get("type", "quote")
                
                if msg_type == "quote" and RecordingType.QUOTE in config.recording_types or RecordingType.ALL in config.recording_types:
                    await self._record_quote_internal(session, message)
                elif msg_type == "signal" and RecordingType.SIGNAL in config.recording_types or RecordingType.ALL in config.recording_types:
                    await self._record_signal_internal(session, message)
                elif msg_type == "order" and RecordingType.ORDER in config.recording_types or RecordingType.ALL in config.recording_types:
                    await self._record_order_internal(session, message)
                    
        except asyncio.CancelledError:
            logger.info(f"Recording session {session.session_id} cancelled")
        except Exception as e:
            logger.error(f"Recording error: {e}")
            session.error_count += 1
            session.last_error = str(e)
    
    async def _periodic_flush(self, session: RecordingSession) -> None:
        """
        定期刷新缓冲区 / Periodic buffer flush
        
        Args:
            session: 录制会话 / Recording session
        """
        try:
            interval = session.config.flush_interval_seconds
            
            while session.status == RecordingStatus.RECORDING:
                await asyncio.sleep(interval)
                await self._flush_buffers(session)
                
        except asyncio.CancelledError:
            # 最后刷新一次 / Final flush
            await self._flush_buffers(session)
    
    async def record_quote(
        self,
        session_id: UUID,
        data: Dict[str, Any]
    ) -> RecordedQuote:
        """
        录制行情数据 / Record quote data
        
        Args:
            session_id: 会话ID / Session ID
            data: 行情数据 / Quote data
            
        Returns:
            RecordedQuote: 录制的行情 / Recorded quote
        """
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        return await self._record_quote_internal(session, data)
    
    async def _record_quote_internal(
        self,
        session: RecordingSession,
        data: Dict[str, Any]
    ) -> RecordedQuote:
        """
        内部行情录制 / Internal quote recording
        
        Args:
            session: 录制会话 / Recording session
            data: 行情数据 / Quote data
            
        Returns:
            RecordedQuote: 录制的行情 / Recorded quote
        """
        receive_time = datetime.utcnow()
        
        quote = RecordedQuote(
            session_id=session.session_id,
            symbol=data.get("symbol", ""),
            timestamp=data.get("timestamp", receive_time),
            price=data.get("price", data.get("close", 0)),
            open=data.get("open"),
            high=data.get("high"),
            low=data.get("low"),
            close=data.get("close"),
            volume=data.get("volume", 0),
            amount=data.get("amount", 0),
            bid_price=data.get("bid_price"),
            bid_volume=data.get("bid_volume"),
            ask_price=data.get("ask_price"),
            ask_volume=data.get("ask_volume"),
            receive_timestamp=receive_time,
            source=data.get("source", "unknown"),
            sequence_no=data.get("sequence_no", session.quote_count),
        )
        
        # 计算延迟 / Calculate latency
        quote.calculate_latency()
        
        # 添加到缓冲区 / Add to buffer
        self._quote_buffers[session.session_id].append(quote)
        session.quote_count += 1
        session.total_records += 1
        
        # 更新统计 / Update statistics
        self._update_latency_stats(session, quote.latency_ms)
        
        # 检查是否需要刷新 / Check if flush needed
        if len(self._quote_buffers[session.session_id]) >= session.config.buffer_size:
            await self._flush_quotes(session)
        
        return quote
    
    async def record_signal(
        self,
        session_id: UUID,
        data: Dict[str, Any]
    ) -> RecordedSignal:
        """
        录制信号数据 / Record signal data
        
        Args:
            session_id: 会话ID / Session ID
            data: 信号数据 / Signal data
            
        Returns:
            RecordedSignal: 录制的信号 / Recorded signal
        """
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        return await self._record_signal_internal(session, data)
    
    async def _record_signal_internal(
        self,
        session: RecordingSession,
        data: Dict[str, Any]
    ) -> RecordedSignal:
        """
        内部信号录制 / Internal signal recording
        """
        receive_time = datetime.utcnow()
        
        signal = RecordedSignal(
            session_id=session.session_id,
            signal_id=data.get("signal_id", ""),
            symbol=data.get("symbol", ""),
            direction=data.get("direction", 0),
            strength=data.get("strength", 0),
            confidence=data.get("confidence", 0),
            signal_price=data.get("price", data.get("signal_price", 0)),
            model_id=data.get("model_id"),
            model_version=data.get("model_version"),
            strategy_id=data.get("strategy_id"),
            signal_timestamp=data.get("timestamp", receive_time),
            receive_timestamp=receive_time,
            metadata=data.get("metadata", {}),
        )
        
        # 计算延迟 / Calculate latency
        if isinstance(signal.signal_timestamp, datetime):
            signal.latency_ms = (receive_time - signal.signal_timestamp).total_seconds() * 1000
        
        self._signal_buffers[session.session_id].append(signal)
        session.signal_count += 1
        session.total_records += 1
        
        return signal
    
    async def record_order(
        self,
        session_id: UUID,
        data: Dict[str, Any]
    ) -> RecordedOrder:
        """
        录制订单数据 / Record order data
        
        Args:
            session_id: 会话ID / Session ID
            data: 订单数据 / Order data
            
        Returns:
            RecordedOrder: 录制的订单 / Recorded order
        """
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        return await self._record_order_internal(session, data)
    
    async def _record_order_internal(
        self,
        session: RecordingSession,
        data: Dict[str, Any]
    ) -> RecordedOrder:
        """
        内部订单录制 / Internal order recording
        """
        receive_time = datetime.utcnow()
        
        order = RecordedOrder(
            session_id=session.session_id,
            order_id=data.get("order_id", ""),
            symbol=data.get("symbol", ""),
            side=data.get("side", ""),
            order_type=data.get("order_type", "market"),
            quantity=data.get("quantity", 0),
            price=data.get("price"),
            status=data.get("status", "pending"),
            filled_quantity=data.get("filled_quantity", 0),
            filled_price=data.get("filled_price", 0),
            signal_id=data.get("signal_id"),
            strategy_id=data.get("strategy_id"),
            order_timestamp=data.get("timestamp", receive_time),
            receive_timestamp=receive_time,
            filled_timestamp=data.get("filled_timestamp"),
        )
        
        self._order_buffers[session.session_id].append(order)
        session.order_count += 1
        session.total_records += 1
        
        return order
    
    def _update_latency_stats(self, session: RecordingSession, latency_ms: float) -> None:
        """
        更新延迟统计 / Update latency statistics
        """
        # quote_count已经在调用前增加了 / quote_count already incremented before call
        n = session.quote_count
        if n <= 0:
            n = 1
        
        if n == 1:
            session.avg_latency_ms = latency_ms
            session.min_latency_ms = latency_ms
            session.max_latency_ms = latency_ms
        else:
            # 增量平均 / Incremental average
            session.avg_latency_ms = session.avg_latency_ms + (latency_ms - session.avg_latency_ms) / n
            session.min_latency_ms = min(session.min_latency_ms, latency_ms)
            session.max_latency_ms = max(session.max_latency_ms, latency_ms)
    
    async def _flush_buffers(self, session: RecordingSession) -> None:
        """
        刷新所有缓冲区 / Flush all buffers
        """
        await self._flush_quotes(session)
        await self._flush_signals(session)
        await self._flush_orders(session)
        session.last_flush_at = datetime.utcnow()
    
    async def _flush_quotes(self, session: RecordingSession) -> None:
        """
        刷新行情缓冲区 / Flush quote buffer
        """
        buffer = self._quote_buffers.get(session.session_id, [])
        if not buffer:
            return
        
        try:
            # 写入Parquet文件 / Write to Parquet file
            session_path = self._storage_path / str(session.session_id)
            file_path = session_path / f"quotes_{session.file_count}.parquet"
            
            await self._write_parquet(file_path, [q.model_dump() for q in buffer])
            
            session.file_count += 1
            session.storage_size_bytes += file_path.stat().st_size if file_path.exists() else 0
            
            # 清空缓冲区 / Clear buffer
            self._quote_buffers[session.session_id] = []
            
        except Exception as e:
            logger.error(f"Failed to flush quotes: {e}")
            session.error_count += 1
            session.last_error = str(e)
    
    async def _flush_signals(self, session: RecordingSession) -> None:
        """
        刷新信号缓冲区 / Flush signal buffer
        """
        buffer = self._signal_buffers.get(session.session_id, [])
        if not buffer:
            return
        
        try:
            session_path = self._storage_path / str(session.session_id)
            file_path = session_path / f"signals_{session.file_count}.parquet"
            
            await self._write_parquet(file_path, [s.model_dump() for s in buffer])
            
            self._signal_buffers[session.session_id] = []
            
        except Exception as e:
            logger.error(f"Failed to flush signals: {e}")
    
    async def _flush_orders(self, session: RecordingSession) -> None:
        """
        刷新订单缓冲区 / Flush order buffer
        """
        buffer = self._order_buffers.get(session.session_id, [])
        if not buffer:
            return
        
        try:
            session_path = self._storage_path / str(session.session_id)
            file_path = session_path / f"orders_{session.file_count}.parquet"
            
            await self._write_parquet(file_path, [o.model_dump() for o in buffer])
            
            self._order_buffers[session.session_id] = []
            
        except Exception as e:
            logger.error(f"Failed to flush orders: {e}")
    
    async def _write_parquet(self, file_path: Path, data: List[Dict]) -> None:
        """
        写入Parquet文件 / Write Parquet file
        """
        try:
            import pandas as pd
            df = pd.DataFrame(data)
            df.to_parquet(file_path, index=False)
        except ImportError:
            # 如果没有pandas，写入JSON / Write JSON if no pandas
            import json
            json_path = file_path.with_suffix(".json")
            with open(json_path, "w") as f:
                json.dump(data, f, default=str)
    
    async def stop_recording(self, session_id: UUID) -> RecordingSession:
        """
        停止录制 / Stop recording
        
        Args:
            session_id: 会话ID / Session ID
            
        Returns:
            RecordingSession: 更新后的会话 / Updated session
        """
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        # 取消任务 / Cancel tasks
        for task_key in [session_id, f"{session_id}_flush"]:
            if task_key in self._running_tasks:
                task = self._running_tasks[task_key]
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                del self._running_tasks[task_key]
        
        # 最后刷新 / Final flush
        await self._flush_buffers(session)
        
        session.status = RecordingStatus.STOPPED
        session.stopped_at = datetime.utcnow()
        
        logger.info(f"Stopped recording session {session_id}")
        
        return session
    
    async def replay(
        self,
        config: ReplayConfig
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        回放录制数据 / Replay recorded data
        
        Args:
            config: 回放配置 / Replay configuration
            
        Yields:
            Dict[str, Any]: 数据记录 / Data record
        """
        session = self._sessions.get(config.session_id)
        if not session:
            raise ValueError(f"Session {config.session_id} not found")
        
        session_path = self._storage_path / str(config.session_id)
        
        # 加载所有数据 / Load all data
        all_data = []
        
        if config.include_quotes:
            all_data.extend(await self._load_parquet_files(session_path, "quotes_*.parquet"))
        if config.include_signals:
            all_data.extend(await self._load_parquet_files(session_path, "signals_*.parquet"))
        if config.include_orders:
            all_data.extend(await self._load_parquet_files(session_path, "orders_*.parquet"))
        
        # 按时间排序 / Sort by timestamp
        all_data.sort(key=lambda x: x.get("timestamp", x.get("receive_timestamp", datetime.min)))
        
        # 过滤 / Filter
        if config.start_time:
            all_data = [d for d in all_data if d.get("timestamp", d.get("receive_timestamp")) >= config.start_time]
        if config.end_time:
            all_data = [d for d in all_data if d.get("timestamp", d.get("receive_timestamp")) <= config.end_time]
        if config.symbols:
            all_data = [d for d in all_data if d.get("symbol") in config.symbols]
        
        # 回放 / Replay
        last_time = None
        for record in all_data:
            current_time = record.get("timestamp", record.get("receive_timestamp"))
            
            # 模拟时间间隔 / Simulate time interval
            if last_time and config.speed_multiplier < 100:
                if isinstance(current_time, datetime) and isinstance(last_time, datetime):
                    interval = (current_time - last_time).total_seconds()
                    sleep_time = interval / config.speed_multiplier
                    if 0 < sleep_time < 1:
                        await asyncio.sleep(sleep_time)
            
            yield record
            last_time = current_time
    
    async def _load_parquet_files(
        self,
        path: Path,
        pattern: str
    ) -> List[Dict[str, Any]]:
        """
        加载Parquet文件 / Load Parquet files
        """
        import glob
        
        all_data = []
        
        for file_path in glob.glob(str(path / pattern)):
            try:
                import pandas as pd
                df = pd.read_parquet(file_path)
                all_data.extend(df.to_dict("records"))
            except Exception as e:
                logger.error(f"Failed to load {file_path}: {e}")
        
        return all_data
    
    async def export(self, config: ExportConfig) -> ExportResult:
        """
        导出数据 / Export data
        
        Args:
            config: 导出配置 / Export configuration
            
        Returns:
            ExportResult: 导出结果 / Export result
        """
        result = ExportResult(
            session_id=config.session_id,
            config=config,
        )
        
        start_time = time.perf_counter()
        
        try:
            session = self._sessions.get(config.session_id)
            if not session:
                raise ValueError(f"Session {config.session_id} not found")
            
            session_path = self._storage_path / str(config.session_id)
            output_path = Path(config.output_path)
            output_path.mkdir(parents=True, exist_ok=True)
            
            # 加载数据 / Load data
            quotes = []
            signals = []
            orders = []
            
            if config.include_quotes:
                quotes = await self._load_parquet_files(session_path, "quotes_*.parquet")
            if config.include_signals:
                signals = await self._load_parquet_files(session_path, "signals_*.parquet")
            if config.include_orders:
                orders = await self._load_parquet_files(session_path, "orders_*.parquet")
            
            # 导出 / Export
            output_files = []
            
            if quotes:
                file_path = await self._export_data(
                    quotes, output_path / f"quotes.{config.format.value}",
                    config.format, config.compress
                )
                output_files.append(str(file_path))
                result.quote_count = len(quotes)
            
            if signals:
                file_path = await self._export_data(
                    signals, output_path / f"signals.{config.format.value}",
                    config.format, config.compress
                )
                output_files.append(str(file_path))
                result.signal_count = len(signals)
            
            if orders:
                file_path = await self._export_data(
                    orders, output_path / f"orders.{config.format.value}",
                    config.format, config.compress
                )
                output_files.append(str(file_path))
                result.order_count = len(orders)
            
            result.output_files = output_files
            result.success = True
            result.file_size_bytes = sum(
                Path(f).stat().st_size for f in output_files if Path(f).exists()
            )
            
        except Exception as e:
            result.success = False
            result.error_message = str(e)
            logger.error(f"Export failed: {e}")
        
        result.completed_at = datetime.utcnow()
        result.duration_seconds = time.perf_counter() - start_time
        
        return result
    
    async def _export_data(
        self,
        data: List[Dict],
        file_path: Path,
        format: ExportFormat,
        compress: bool
    ) -> Path:
        """
        导出数据到文件 / Export data to file
        """
        import pandas as pd
        
        df = pd.DataFrame(data)
        
        if format == ExportFormat.PARQUET:
            compression = "gzip" if compress else None
            df.to_parquet(file_path, index=False, compression=compression)
        elif format == ExportFormat.CSV:
            compression = "gzip" if compress else None
            if compress:
                file_path = file_path.with_suffix(".csv.gz")
            df.to_csv(file_path, index=False, compression=compression)
        elif format == ExportFormat.JSON:
            df.to_json(file_path, orient="records", date_format="iso")
        
        return file_path
    
    async def get_session(self, session_id: UUID) -> Optional[RecordingSession]:
        """获取录制会话 / Get recording session"""
        return self._sessions.get(session_id)
    
    async def list_sessions(
        self,
        status: Optional[RecordingStatus] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Tuple[List[RecordingSession], int]:
        """列出录制会话 / List recording sessions"""
        sessions = list(self._sessions.values())
        
        if status:
            sessions = [s for s in sessions if s.status == status]
        
        sessions = [s for s in sessions if s.deleted_at is None]
        sessions.sort(key=lambda s: s.created_at, reverse=True)
        
        total = len(sessions)
        start = (page - 1) * page_size
        end = start + page_size
        
        return sessions[start:end], total
    
    async def delete_session(
        self,
        session_id: UUID,
        hard_delete: bool = False
    ) -> bool:
        """删除录制会话 / Delete recording session"""
        session = self._sessions.get(session_id)
        if not session:
            return False
        
        if session.status == RecordingStatus.RECORDING:
            await self.stop_recording(session_id)
        
        if hard_delete:
            del self._sessions[session_id]
            # 删除存储文件 / Delete storage files
            import shutil
            session_path = self._storage_path / str(session_id)
            if session_path.exists():
                shutil.rmtree(session_path)
        else:
            session.deleted_at = datetime.utcnow()
        
        return True
