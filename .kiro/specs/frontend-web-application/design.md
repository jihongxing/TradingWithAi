# Design Document

## Overview

本设计文档描述AI量化投资决策平台Web前端应用的技术架构、组件设计和实现方案。前端应用与后端FastAPI服务（Phase 1.4 Auth-RBAC、Phase 1.1 Data Pipeline、Phase 1.3 Backtest Engine等）紧密集成，遵循统一的API契约和数据模型。

The Frontend Web Application design document describes the technical architecture, component design, and implementation approach. The frontend integrates closely with backend FastAPI services (Phase 1.4 Auth-RBAC, Phase 1.1 Data Pipeline, Phase 1.3 Backtest Engine, etc.), following unified API contracts and data models.

### Key Design Goals

1. **与后端API一致** - 数据模型、枚举类型与后端Pydantic Schema完全对齐
2. **角色权限集成** - 与Phase 1.4 Auth-RBAC的五角色权限模型无缝对接
3. **版本化追溯** - 支持strategy_version(Git)、data_version(DVC)、model_version(MLflow)三版本绑定
4. **实时数据** - WebSocket订阅quotes/signals/orders/executions频道
5. **可复现性** - 回测复现功能与Phase 1.3 Backtest Engine的VersionBinding一致

### 技术栈

| 类别 | 技术选型 | 版本 | 说明 |
|------|----------|------|------|
| 框架 | React | 18.x | 函数组件 + Hooks |
| 语言 | TypeScript | 5.x | 严格类型检查 |
| 构建工具 | Vite | 5.x | 快速开发构建 |
| 状态管理 | Zustand | 4.x | 轻量级状态管理 |
| 路由 | React Router | 6.x | 声明式路由 |
| UI组件库 | Ant Design | 5.x | 企业级组件库（深色主题） |
| 图表库 | ECharts | 5.x | 金融图表 |
| K线图 | TradingView Lightweight Charts | 4.x | 专业K线 |
| HTTP客户端 | Axios | 1.x | 请求拦截器 |
| WebSocket | reconnecting-websocket | 1.x | 自动重连 |
| 代码编辑器 | Monaco Editor | 0.45.x | 策略编辑 |
| 国际化 | react-i18next | 14.x | 多语言支持 |
| 测试框架 | Vitest + React Testing Library | - | 单元测试 |
| 属性测试 | fast-check | 3.x | 属性基测试（与后端Hypothesis对应） |

### 项目结构

```
frontend/
├── public/                     # 静态资源
│   ├── favicon.ico
│   └── locales/               # 国际化资源
│       ├── zh-CN/
│       └── en-US/
├── src/
│   ├── api/                   # API层
│   │   ├── client.ts          # Axios实例配置
│   │   ├── auth.ts            # 认证API
│   │   ├── data.ts            # 数据服务API
│   │   ├── models.ts          # 模型服务API
│   │   ├── strategies.ts      # 策略服务API
│   │   ├── trading.ts         # 交易服务API
│   │   ├── risk.ts            # 风控服务API
│   │   └── types.ts           # API类型定义
│   ├── components/            # 通用组件
│   │   ├── charts/            # 图表组件
│   │   │   ├── CandlestickChart.tsx
│   │   │   ├── EquityCurve.tsx
│   │   │   ├── DrawdownChart.tsx
│   │   │   ├── HeatmapChart.tsx
│   │   │   └── RealtimeQuote.tsx
│   │   ├── tables/            # 表格组件
│   │   │   ├── DataTable.tsx
│   │   │   └── VirtualTable.tsx
│   │   ├── forms/             # 表单组件
│   │   │   ├── CronEditor.tsx
│   │   │   ├── SymbolSelector.tsx
│   │   │   └── JsonEditor.tsx
│   │   ├── layout/            # 布局组件
│   │   │   ├── AppLayout.tsx
│   │   │   ├── Sidebar.tsx
│   │   │   └── Header.tsx
│   │   └── common/            # 通用组件
│   │       ├── Loading.tsx
│   │       ├── ErrorBoundary.tsx
│   │       └── ConfirmModal.tsx
│   ├── pages/                 # 页面组件
│   │   ├── auth/              # 认证页面
│   │   ├── dashboard/         # 仪表板
│   │   ├── data/              # 数据管理
│   │   ├── models/            # 模型管理
│   │   ├── strategies/        # 策略管理
│   │   ├── backtest/          # 回测分析
│   │   ├── trading/           # 交易执行
│   │   ├── risk/              # 风控管理
│   │   ├── monitor/           # 监控告警
│   │   ├── system/            # 系统管理
│   │   └── audit/             # 审计日志
│   ├── stores/                # 状态管理
│   │   ├── authStore.ts
│   │   ├── tradingStore.ts
│   │   ├── riskStore.ts
│   │   └── notificationStore.ts
│   ├── hooks/                 # 自定义Hooks
│   │   ├── useAuth.ts
│   │   ├── useWebSocket.ts
│   │   ├── useApi.ts
│   │   └── usePermission.ts
│   ├── utils/                 # 工具函数
│   │   ├── format.ts          # 格式化
│   │   ├── validators.ts      # 验证器
│   │   └── constants.ts       # 常量
│   ├── types/                 # 类型定义
│   │   ├── api.ts
│   │   ├── models.ts
│   │   └── enums.ts
│   ├── styles/                # 样式
│   │   ├── theme.ts           # 主题配置
│   │   └── global.css
│   ├── App.tsx
│   ├── main.tsx
│   └── router.tsx
├── tests/                     # 测试文件
│   ├── unit/
│   └── property/              # 属性测试
├── package.json
├── vite.config.ts
├── tsconfig.json
└── .env.example
```

---

## Architecture

### 整体架构图

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              React Frontend                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                         Pages (路由页面)                              │   │
│  │  Dashboard | Data | Models | Strategies | Backtest | Trading | ...  │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│  ┌─────────────────────────────────┼─────────────────────────────────┐     │
│  │                         Components (组件层)                         │     │
│  │  ┌───────────┐  ┌───────────┐  ┌───────────┐  ┌───────────┐      │     │
│  │  │  Charts   │  │  Tables   │  │   Forms   │  │  Layout   │      │     │
│  │  └───────────┘  └───────────┘  └───────────┘  └───────────┘      │     │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│  ┌─────────────────────────────────┼─────────────────────────────────┐     │
│  │                    State Management (状态管理)                      │     │
│  │  ┌───────────┐  ┌───────────┐  ┌───────────┐  ┌───────────┐      │     │
│  │  │ AuthStore │  │TradingStore│ │ RiskStore │  │NotifyStore│      │     │
│  │  └───────────┘  └───────────┘  └───────────┘  └───────────┘      │     │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│  ┌─────────────────────────────────┼─────────────────────────────────┐     │
│  │                      Services (服务层)                              │     │
│  │  ┌───────────────────────┐  ┌───────────────────────┐            │     │
│  │  │    API Client         │  │   WebSocket Client    │            │     │
│  │  │  (Axios + 拦截器)      │  │  (自动重连 + 心跳)     │            │     │
│  │  └───────────────────────┘  └───────────────────────┘            │     │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
                                     │
                    ┌────────────────┴────────────────┐
                    ▼                                 ▼
          ┌─────────────────┐              ┌─────────────────┐
          │  FastAPI REST   │              │    WebSocket    │
          │  /api/v1/*      │              │   /ws/*         │
          └─────────────────┘              └─────────────────┘
```

### 数据流架构

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              数据流架构                                      │
└─────────────────────────────────────────────────────────────────────────────┘

用户操作 ──▶ Component ──▶ Store Action ──▶ API Call ──▶ Backend
                │                              │
                │                              ▼
                │                         Response
                │                              │
                ◀──────── Store Update ◀───────┘
                │
                ▼
           UI Re-render

WebSocket数据流:
Backend ──▶ WebSocket ──▶ Store Update ──▶ Component ──▶ UI Update
```

---

## Components and Interfaces

### API客户端接口

```typescript
// src/api/client.ts
import axios, { AxiosInstance, AxiosRequestConfig } from 'axios';
import { v4 as uuidv4 } from 'uuid';

interface ApiResponse<T> {
  success: boolean;
  code: number;
  message: string;
  data: T;
  timestamp: string;
  request_id: string;
}

interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  has_next: boolean;
  has_prev: boolean;
}

const createApiClient = (): AxiosInstance => {
  const client = axios.create({
    baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
    timeout: 30000,
    headers: {
      'Content-Type': 'application/json',
    },
  });

  // 请求拦截器
  client.interceptors.request.use((config) => {
    const token = localStorage.getItem('jwt_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    config.headers['X-Request-ID'] = uuidv4();
    return config;
  });

  // 响应拦截器
  client.interceptors.response.use(
    (response) => response.data,
    async (error) => {
      if (error.response?.status === 401) {
        // 尝试刷新令牌
        const refreshed = await refreshToken();
        if (!refreshed) {
          // 跳转登录页
          window.location.href = '/login';
        }
      }
      return Promise.reject(error);
    }
  );

  return client;
};

export const apiClient = createApiClient();
```

### WebSocket客户端接口

```typescript
// src/hooks/useWebSocket.ts
import { useEffect, useRef, useCallback } from 'react';
import ReconnectingWebSocket from 'reconnecting-websocket';

interface WebSocketMessage {
  type: string;
  channel: string;
  data: unknown;
  timestamp: string;
}

interface UseWebSocketOptions {
  url: string;
  channels: string[];
  onMessage: (message: WebSocketMessage) => void;
  onConnect?: () => void;
  onDisconnect?: () => void;
}

export const useWebSocket = (options: UseWebSocketOptions) => {
  const wsRef = useRef<ReconnectingWebSocket | null>(null);
  const { url, channels, onMessage, onConnect, onDisconnect } = options;

  useEffect(() => {
    const token = localStorage.getItem('jwt_token');
    const wsUrl = `${url}?token=${token}`;
    
    wsRef.current = new ReconnectingWebSocket(wsUrl, [], {
      maxRetries: 10,
      reconnectionDelayGrowFactor: 1.5,
    });

    wsRef.current.onopen = () => {
      // 订阅频道
      channels.forEach(channel => {
        wsRef.current?.send(JSON.stringify({
          action: 'subscribe',
          channel,
        }));
      });
      onConnect?.();
    };

    wsRef.current.onmessage = (event) => {
      const message = JSON.parse(event.data) as WebSocketMessage;
      onMessage(message);
    };

    wsRef.current.onclose = () => {
      onDisconnect?.();
    };

    return () => {
      wsRef.current?.close();
    };
  }, [url, channels]);

  const send = useCallback((data: unknown) => {
    wsRef.current?.send(JSON.stringify(data));
  }, []);

  return { send };
};
```

### 状态管理Store

```typescript
// src/stores/authStore.ts
import { create } from 'zustand';
import { persist } from 'zustand/middleware';

interface User {
  id: string;
  username: string;
  email: string;
  role: 'researcher' | 'trader' | 'risk_manager' | 'auditor' | 'admin';
  permissions: string[];
}

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
  refreshToken: () => Promise<boolean>;
  hasPermission: (permission: string) => boolean;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      token: null,
      isAuthenticated: false,

      login: async (username, password) => {
        const response = await apiClient.post('/auth/login', { username, password });
        set({
          user: response.data.user,
          token: response.data.token,
          isAuthenticated: true,
        });
        localStorage.setItem('jwt_token', response.data.token);
      },

      logout: () => {
        set({ user: null, token: null, isAuthenticated: false });
        localStorage.removeItem('jwt_token');
      },

      refreshToken: async () => {
        try {
          const response = await apiClient.post('/auth/refresh');
          set({ token: response.data.token });
          localStorage.setItem('jwt_token', response.data.token);
          return true;
        } catch {
          get().logout();
          return false;
        }
      },

      hasPermission: (permission) => {
        const { user } = get();
        return user?.permissions.includes(permission) ?? false;
      },
    }),
    { name: 'auth-storage' }
  )
);
```

```typescript
// src/stores/tradingStore.ts
import { create } from 'zustand';

interface Position {
  symbol: string;
  quantity: number;
  cost_price: number;
  current_price: number;
  pnl: number;
  pnl_ratio: number;
}

interface Order {
  order_id: string;
  symbol: string;
  order_type: 'market' | 'limit' | 'stop' | 'stop_limit';
  action: 'buy' | 'sell';
  quantity: number;
  price?: number;
  status: 'pending' | 'submitted' | 'partial' | 'filled' | 'cancelled' | 'rejected';
  created_time: string;
}

interface Signal {
  signal_id: string;
  strategy_id: string;
  symbol: string;
  action: 'buy' | 'sell' | 'hold';
  strength: number;
  signal_time: string;
}

interface TradingState {
  positions: Position[];
  orders: Order[];
  signals: Signal[];
  accountInfo: {
    total_assets: number;
    available_funds: number;
    frozen_funds: number;
  } | null;
  
  setPositions: (positions: Position[]) => void;
  setOrders: (orders: Order[]) => void;
  addSignal: (signal: Signal) => void;
  updateOrderStatus: (orderId: string, status: Order['status']) => void;
  setAccountInfo: (info: TradingState['accountInfo']) => void;
}

export const useTradingStore = create<TradingState>((set) => ({
  positions: [],
  orders: [],
  signals: [],
  accountInfo: null,

  setPositions: (positions) => set({ positions }),
  setOrders: (orders) => set({ orders }),
  addSignal: (signal) => set((state) => ({ 
    signals: [signal, ...state.signals].slice(0, 100) 
  })),
  updateOrderStatus: (orderId, status) => set((state) => ({
    orders: state.orders.map(o => 
      o.order_id === orderId ? { ...o, status } : o
    ),
  })),
  setAccountInfo: (accountInfo) => set({ accountInfo }),
}));
```

---

## Data Models

### 核心类型定义（与后端Pydantic Schema对齐）

以下类型定义与后端API契约完全一致，确保前后端数据模型统一。

```typescript
// src/types/enums.ts
// 与后端 src/core/contracts 中的枚举保持一致

export enum TimeGranularity {
  TICK = 'tick',
  MINUTE_1 = '1m',
  MINUTE_5 = '5m',
  MINUTE_15 = '15m',
  MINUTE_30 = '30m',
  HOUR_1 = '1h',
  HOUR_4 = '4h',
  DAY_1 = '1d',
  WEEK_1 = '1w',
  MONTH_1 = '1M',
}

export enum MarketType {
  A_SHARE = 'a_share',
  US_STOCK = 'us_stock',
  HK_STOCK = 'hk_stock',
  CRYPTO = 'crypto',
  FUTURES = 'futures',
  OPTIONS = 'options',
}

export enum OrderStatus {
  PENDING = 'pending',
  SUBMITTED = 'submitted',
  PARTIAL = 'partial',
  FILLED = 'filled',
  CANCELLED = 'cancelled',
  REJECTED = 'rejected',
}

export enum SignalAction {
  BUY = 'buy',
  SELL = 'sell',
  HOLD = 'hold',
}

export enum StrategyStatus {
  DRAFT = 'draft',
  PENDING_REVIEW = 'pending_review',
  PUBLISHED = 'published',
  SIMULATING = 'simulating',
  SHADOW = 'shadow',
  LIVE = 'live',
  STOPPED = 'stopped',
  ARCHIVED = 'archived',
}

// 与 Phase 1.3 Backtest Engine 的 BacktestStatus 对齐
export enum BacktestStatus {
  PENDING = 'pending',
  RUNNING = 'running',
  COMPLETED = 'completed',
  FAILED = 'failed',
  TIMEOUT = 'timeout',
  CANCELLED = 'cancelled',
}

// 与 Phase 1.4 Auth-RBAC 的 Role 枚举对齐
export enum Role {
  RESEARCHER = 'researcher',
  TRADER = 'trader',
  RISK_MANAGER = 'risk_manager',
  AUDITOR = 'auditor',
  ADMIN = 'admin',
}

export enum UserStatus {
  ACTIVE = 'active',
  DISABLED = 'disabled',
  LOCKED = 'locked',
}
```

```typescript
// src/types/models.ts
import { TimeGranularity, MarketType, OrderStatus, SignalAction, BacktestStatus, Role, UserStatus } from './enums';

// ============================================
// 用户与认证（与 Phase 1.4 Auth-RBAC 对齐）
// ============================================

export interface User {
  id: string;
  username: string;
  email: string;
  role: Role;
  status: UserStatus;
  created_at: string;
  updated_at: string;
  last_login?: string;
  permissions: string[];
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;  // "Bearer"
  expires_in: number;  // 秒
}

export interface Permission {
  resource: string;  // strategies, backtests, models, trading, admin
  action: 'create' | 'read' | 'update' | 'delete' | 'execute';
  scope: 'own' | 'all';
}

// ============================================
// 数据管道（与 Phase 1.1 Data Pipeline 对齐）
// ============================================

// K线数据 - 与后端 MarketData 契约一致
export interface OHLCVBar {
  symbol: string;
  timestamp: string;  // ISO 8601 UTC
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  amount?: number;
  granularity: TimeGranularity;
  market: MarketType;
  data_source: string;
  data_version?: string;
}

export interface DataVersion {
  version_id: string;
  created_at: string;
  source: string;
  symbols_count: number;
  start_date: string;
  end_date: string;
  row_count: number;
  checksum: string;
  metadata: Record<string, unknown>;
}

// 特征向量
export interface FeatureVector {
  symbol: string;
  timestamp: string;
  features: Record<string, number>;
  feature_version: string;
}

// 模型预测
export interface ModelPrediction {
  prediction_id: string;
  model_id: string;
  model_version: string;
  symbol: string;
  prediction_time: string;
  target_time: string;
  prediction_type: 'price' | 'direction' | 'probability' | 'return' | 'volatility';
  value: number;
  confidence: number;
  lower_bound?: number;
  upper_bound?: number;
}

// 交易信号
export interface TradingSignal {
  signal_id: string;
  strategy_id: string;
  strategy_version: string;
  symbol: string;
  signal_time: string;
  action: SignalAction;
  strength: number;
  source_prediction_id: string;
  suggested_price?: number;
  suggested_quantity?: number;
  stop_loss_price?: number;
  take_profit_price?: number;
}

// 订单
export interface Order {
  order_id: string;
  signal_id: string;
  symbol: string;
  order_type: 'market' | 'limit' | 'stop' | 'stop_limit';
  action: SignalAction;
  quantity: number;
  price?: number;
  stop_price?: number;
  status: OrderStatus;
  created_time: string;
  updated_time: string;
  filled_quantity: number;
  filled_price?: number;
  commission: number;
  slippage: number;
  risk_check_passed: boolean;
}

// ============================================
// 回测引擎（与 Phase 1.3 Backtest Engine 对齐）
// ============================================

// 版本绑定 - 确保回测可复现性
export interface VersionBinding {
  strategy_version: string;  // Git commit hash
  data_version: string;      // DVC version
  model_version?: string;    // MLflow version
  captured_at: string;
}

// 回测配置 - 与后端 BacktestConfig 一致
export interface BacktestConfig {
  symbols: string[];
  start_date: string;
  end_date: string;
  initial_capital: number;
  market: MarketType;
  commission?: CommissionConfig;
  slippage?: SlippageConfig;
  benchmark_symbol?: string;
  timeout_seconds: number;
  data_version?: string;
  model_id?: string;
  model_version?: string;
}

export interface CommissionConfig {
  rate: number;           // 费率，默认0.0003
  min_fee: number;        // 最低手续费，默认5.0
  stamp_duty: number;     // 印花税(卖出)，默认0.001
  stamp_duty_side: string; // 印花税方向
}

export interface SlippageConfig {
  rate: number;           // 滑点率，默认0.001
  fixed_amount: number;   // 固定滑点
}

// 回测结果 - 与后端 BacktestResult 完全一致
export interface BacktestResult {
  backtest_id: string;
  strategy_id: string;
  config: BacktestConfig;
  version_binding: VersionBinding;
  status: BacktestStatus;
  metrics?: BacktestMetrics;
  equity_curve: EquityPoint[];
  trades: TradeRecord[];
  drawdown?: DrawdownAnalysis;
  benchmark_metrics?: BacktestMetrics;
  started_at: string;
  completed_at?: string;
  execution_time_seconds: number;
  error_message?: string;
  is_reproducible: boolean;
}

export interface BacktestMetrics {
  total_return: number;
  total_return_percent: number;
  annual_return: number;
  sharpe_ratio: number;
  sortino_ratio: number;
  calmar_ratio: number;
  max_drawdown: number;
  volatility: number;
  win_rate: number;
  profit_factor: number;
  total_trades: number;
  avg_trade_return: number;
  avg_win: number;
  avg_loss: number;
  gross_return: number;
  net_return: number;
  total_commission: number;
  total_slippage: number;
}

export interface EquityPoint {
  date: string;
  equity: number;
  cash: number;
  position_value: number;
  daily_return: number;
}

export interface DrawdownAnalysis {
  max_drawdown: number;
  max_drawdown_percent: number;
  drawdown_start: string;
  drawdown_end: string;
  recovery_date?: string;
  drawdown_duration_days: number;
  recovery_duration_days?: number;
}

export interface TradeRecord {
  trade_id: string;
  timestamp: string;
  symbol: string;
  side: 'buy' | 'sell';
  quantity: number;
  price: number;
  execution_price: number;
  commission: number;
  pnl: number;
  cumulative_pnl: number;
}

export interface BacktestProgress {
  backtest_id: string;
  status: BacktestStatus;
  progress_percent: number;
  current_date?: string;
  elapsed_seconds: number;
  estimated_remaining_seconds?: number;
}

// 风控规则
export interface RiskRule {
  rule_id: string;
  name: string;
  rule_type: string;
  parameters: Record<string, unknown>;
  enabled: boolean;
  priority: number;
}

// 风控事件
export interface RiskEvent {
  event_id: string;
  event_type: string;
  severity: 'warning' | 'critical' | 'emergency';
  message: string;
  triggered_rule: string;
  status: 'pending' | 'processing' | 'resolved' | 'ignored';
  created_time: string;
}

// ============================================
// API响应格式（与后端统一响应结构对齐）
// ============================================

export interface ApiResponse<T> {
  success: boolean;
  code: number;
  message: string;
  data: T;
  timestamp: string;
  request_id: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface ErrorDetail {
  field?: string;
  message: string;
  code: string;
}

export interface ErrorResponse {
  success: false;
  code: number;
  message: string;
  errors: ErrorDetail[];
  timestamp: string;
  request_id: string;
  trace_id?: string;
}

// ============================================
// 审计日志（与 Phase 1.7 Audit Log 对齐）
// ============================================

export interface AuditEntry {
  id: string;
  user_id: string;
  username: string;
  action: string;
  resource: string;
  resource_id?: string;
  request_method: string;
  request_path: string;
  request_body?: Record<string, unknown>;
  response_status: number;
  ip_address: string;
  user_agent: string;
  timestamp: string;
  duration_ms: number;
}
```

### 错误码定义（与后端ErrorCode对齐）

```typescript
// src/types/errorCodes.ts
// 与后端各模块的ErrorCode保持一致

// Auth错误码 (Phase 1.4)
export const AuthErrorCode = {
  INVALID_CREDENTIALS: '40101',
  TOKEN_EXPIRED: '40102',
  TOKEN_INVALID: '40103',
  TOKEN_REVOKED: '40104',
  ACCOUNT_LOCKED: '40105',
  ACCOUNT_DISABLED: '40106',
  PERMISSION_DENIED: '40301',
  USER_NOT_FOUND: '40401',
  USER_EXISTS: '40901',
} as const;

// Backtest错误码 (Phase 1.3)
export const BacktestErrorCode = {
  INVALID_CONFIG: '50001',
  INVALID_DATE_RANGE: '50002',
  SYMBOL_NOT_FOUND: '50003',
  BACKTEST_FAILED: '50101',
  TIMEOUT: '50102',
  RESOURCE_LIMIT: '50103',
  QUEUE_FULL: '50104',
  DATA_NOT_FOUND: '50201',
  DATA_VERSION_MISMATCH: '50202',
  MODEL_PREDICTION_FAILED: '50301',
  MODEL_NOT_AVAILABLE: '50302',
} as const;

// Data Pipeline错误码 (Phase 1.1)
export const DataErrorCode = {
  SOURCE_CONNECTION_FAILED: '51001',
  DATA_VALIDATION_FAILED: '51002',
  VERSION_NOT_FOUND: '51003',
  QUALITY_CHECK_FAILED: '51004',
} as const;
```

---

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Based on the prework analysis, the following correctness properties have been identified:

### Property 1: Authentication Route Protection
*For any* unauthenticated user attempting to access a protected route, the system should redirect to the login page.
**Validates: Requirements 1.1**

### Property 2: Role-Based Menu Rendering
*For any* authenticated user with a specific role, the rendered navigation menu should only contain menu items that the user has permission to access.
**Validates: Requirements 1.3**

### Property 3: Token Refresh Timing
*For any* JWT token with remaining validity less than 5 minutes, the system should automatically trigger a token refresh before the token expires.
**Validates: Requirements 1.4**

### Property 4: Version Binding Consistency
*For any* backtest request with specified versions (strategy_version, data_version, model_version), the submitted request should include all three version identifiers exactly as specified.
**Validates: Requirements 6.2**

### Property 5: Backtest Reproduction Fidelity
*For any* backtest reproduction request, the new backtest should use identical version parameters (strategy_version, data_version, model_version) as the original backtest.
**Validates: Requirements 6.8**

### Property 6: Real-time Order Status Synchronization
*For any* order status change received via WebSocket, the corresponding order in the UI state should be updated to reflect the new status within the same render cycle.
**Validates: Requirements 7.3**

### Property 7: Virtual Table Row Rendering
*For any* dataset with more than 100 rows, the virtual table should only render rows that are currently visible in the viewport, plus a small buffer.
**Validates: Requirements 13.1**

### Property 8: WebSocket Reconnection Behavior
*For any* WebSocket disconnection event, the system should attempt to reconnect with exponential backoff, up to a maximum of 10 retries.
**Validates: Requirements 14.2**

### Property 9: API Error Message Display
*For any* API error response, the system should display a user-friendly error message that includes the error code and a suggested action.
**Validates: Requirements 15.1**

### Property 10: Sensitive Data Masking
*For any* sensitive data field (API keys, phone numbers, emails), the displayed value should be masked according to the masking rules (e.g., API key shows only first 4 and last 4 characters).
**Validates: Requirements 17.3**

### Property 11: Session Timeout Lock
*For any* user session with no activity for 15 minutes, the system should automatically lock the screen and require re-authentication.
**Validates: Requirements 17.7**

### Property 12: Chart Data Rendering Consistency
*For any* OHLCV dataset, the candlestick chart should render all data points in chronological order with correct open/high/low/close values.
**Validates: Requirements 12.1**

---

## Error Handling

### API错误处理策略

```typescript
// src/utils/errorHandler.ts
import { message, notification } from 'antd';

interface ApiError {
  code: number;
  message: string;
  errors?: Array<{
    field?: string;
    message: string;
    code: string;
  }>;
  request_id: string;
}

const ERROR_MESSAGES: Record<number, string> = {
  400: '请求参数错误，请检查输入',
  401: '登录已过期，请重新登录',
  403: '您没有权限执行此操作',
  404: '请求的资源不存在',
  409: '资源冲突，请刷新后重试',
  422: '业务处理失败',
  429: '请求过于频繁，请稍后重试',
  500: '服务器内部错误，请稍后重试',
  503: '服务暂时不可用，请稍后重试',
};

export const handleApiError = (error: ApiError): void => {
  const defaultMessage = ERROR_MESSAGES[error.code] || '未知错误';
  
  if (error.code === 401) {
    // 跳转登录页
    window.location.href = '/login?expired=true';
    return;
  }

  if (error.errors && error.errors.length > 0) {
    // 显示详细错误
    error.errors.forEach(err => {
      message.error(`${err.field ? `${err.field}: ` : ''}${err.message}`);
    });
  } else {
    notification.error({
      message: '操作失败',
      description: error.message || defaultMessage,
      duration: 5,
    });
  }

  // 记录错误日志
  console.error(`[API Error] ${error.code}: ${error.message}`, {
    request_id: error.request_id,
    errors: error.errors,
  });
};
```

### 全局错误边界

```typescript
// src/components/common/ErrorBoundary.tsx
import React, { Component, ErrorInfo, ReactNode } from 'react';
import { Result, Button } from 'antd';

interface Props {
  children: ReactNode;
  fallback?: ReactNode;
}

interface State {
  hasError: boolean;
  error?: Error;
}

export class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo): void {
    console.error('Uncaught error:', error, errorInfo);
    // 上报错误到监控系统
  }

  handleReload = (): void => {
    window.location.reload();
  };

  render(): ReactNode {
    if (this.state.hasError) {
      return this.props.fallback || (
        <Result
          status="error"
          title="页面出错了"
          subTitle="抱歉，页面发生了错误，请刷新重试"
          extra={
            <Button type="primary" onClick={this.handleReload}>
              刷新页面
            </Button>
          }
        />
      );
    }

    return this.props.children;
  }
}
```

### WebSocket错误处理

```typescript
// src/hooks/useWebSocket.ts (错误处理部分)
const handleWebSocketError = (event: Event): void => {
  console.error('WebSocket error:', event);
  
  notification.warning({
    message: '实时连接异常',
    description: '正在尝试重新连接...',
    duration: 3,
  });
};

const handleReconnectFailed = (): void => {
  notification.error({
    message: '连接失败',
    description: '无法建立实时连接，部分功能可能不可用',
    duration: 0,
    btn: (
      <Button type="primary" size="small" onClick={() => window.location.reload()}>
        刷新页面
      </Button>
    ),
  });
};
```

---

## Testing Strategy

### 测试框架配置

本项目采用双重测试策略：
1. **单元测试 (Vitest + React Testing Library)**: 验证具体示例和边界情况
2. **属性测试 (fast-check)**: 验证通用属性在所有输入上成立

### 单元测试示例

```typescript
// tests/unit/stores/authStore.test.ts
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { useAuthStore } from '@/stores/authStore';

describe('AuthStore', () => {
  beforeEach(() => {
    localStorage.clear();
    useAuthStore.setState({ user: null, token: null, isAuthenticated: false });
  });

  it('should login successfully with valid credentials', async () => {
    const { result } = renderHook(() => useAuthStore());
    
    vi.spyOn(global, 'fetch').mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        data: {
          user: { id: '1', username: 'test', role: 'trader' },
          token: 'jwt_token_123',
        },
      }),
    } as Response);

    await act(async () => {
      await result.current.login('test', 'password');
    });

    expect(result.current.isAuthenticated).toBe(true);
    expect(result.current.user?.username).toBe('test');
    expect(localStorage.getItem('jwt_token')).toBe('jwt_token_123');
  });

  it('should clear state on logout', () => {
    const { result } = renderHook(() => useAuthStore());
    
    act(() => {
      useAuthStore.setState({
        user: { id: '1', username: 'test', role: 'trader', email: '', permissions: [] },
        token: 'token',
        isAuthenticated: true,
      });
    });

    act(() => {
      result.current.logout();
    });

    expect(result.current.isAuthenticated).toBe(false);
    expect(result.current.user).toBeNull();
    expect(localStorage.getItem('jwt_token')).toBeNull();
  });
});
```

### 属性测试示例

```typescript
// tests/property/auth.property.test.ts
import { describe, it, expect } from 'vitest';
import * as fc from 'fast-check';
import { hasPermission, filterMenuByRole } from '@/utils/permissions';

/**
 * **Feature: frontend-web-application, Property 2: Role-Based Menu Rendering**
 * **Validates: Requirements 1.3**
 */
describe('Property: Role-Based Menu Rendering', () => {
  const allMenuItems = [
    { key: 'dashboard', permission: 'view:dashboard' },
    { key: 'trading', permission: 'view:trading' },
    { key: 'risk', permission: 'manage:risk' },
    { key: 'admin', permission: 'manage:system' },
  ];

  const rolePermissions: Record<string, string[]> = {
    trader: ['view:dashboard', 'view:trading'],
    risk_manager: ['view:dashboard', 'view:trading', 'manage:risk'],
    admin: ['view:dashboard', 'view:trading', 'manage:risk', 'manage:system'],
  };

  it('should only render menu items user has permission for', () => {
    fc.assert(
      fc.property(
        fc.constantFrom('trader', 'risk_manager', 'admin'),
        (role) => {
          const userPermissions = rolePermissions[role];
          const filteredMenu = filterMenuByRole(allMenuItems, userPermissions);
          
          // 所有渲染的菜单项都应该是用户有权限的
          return filteredMenu.every(item => 
            userPermissions.includes(item.permission)
          );
        }
      ),
      { numRuns: 100 }
    );
  });
});

/**
 * **Feature: frontend-web-application, Property 5: Backtest Reproduction Fidelity**
 * **Validates: Requirements 6.8**
 */
describe('Property: Backtest Reproduction Fidelity', () => {
  interface BacktestResult {
    backtest_id: string;
    strategy_version: string;
    data_version: string;
    model_version: string;
  }

  const createReproduceRequest = (original: BacktestResult) => ({
    strategy_version: original.strategy_version,
    data_version: original.data_version,
    model_version: original.model_version,
    is_reproduction: true,
    original_backtest_id: original.backtest_id,
  });

  it('should use identical version parameters for reproduction', () => {
    fc.assert(
      fc.property(
        fc.record({
          backtest_id: fc.uuid(),
          strategy_version: fc.hexaString({ minLength: 40, maxLength: 40 }),
          data_version: fc.stringMatching(/^v\d+\.\d+\.\d+$/),
          model_version: fc.stringMatching(/^\d+\.\d+\.\d+$/),
        }),
        (originalBacktest) => {
          const reproduceRequest = createReproduceRequest(originalBacktest);
          
          return (
            reproduceRequest.strategy_version === originalBacktest.strategy_version &&
            reproduceRequest.data_version === originalBacktest.data_version &&
            reproduceRequest.model_version === originalBacktest.model_version
          );
        }
      ),
      { numRuns: 100 }
    );
  });
});

/**
 * **Feature: frontend-web-application, Property 10: Sensitive Data Masking**
 * **Validates: Requirements 17.3**
 */
describe('Property: Sensitive Data Masking', () => {
  const maskApiKey = (key: string): string => {
    if (key.length <= 8) return '****';
    return `${key.slice(0, 4)}${'*'.repeat(key.length - 8)}${key.slice(-4)}`;
  };

  const maskPhone = (phone: string): string => {
    if (phone.length !== 11) return phone;
    return `${phone.slice(0, 3)}****${phone.slice(-4)}`;
  };

  const maskEmail = (email: string): string => {
    const [local, domain] = email.split('@');
    if (!domain) return email;
    return `${local.slice(0, 2)}***@${domain}`;
  };

  it('should mask API keys showing only first 4 and last 4 characters', () => {
    fc.assert(
      fc.property(
        fc.string({ minLength: 16, maxLength: 64 }),
        (apiKey) => {
          const masked = maskApiKey(apiKey);
          
          // 应该以原始key的前4位开头
          const startsCorrectly = masked.startsWith(apiKey.slice(0, 4));
          // 应该以原始key的后4位结尾
          const endsCorrectly = masked.endsWith(apiKey.slice(-4));
          // 中间应该是星号
          const middleIsMasked = masked.slice(4, -4).split('').every(c => c === '*');
          
          return startsCorrectly && endsCorrectly && middleIsMasked;
        }
      ),
      { numRuns: 100 }
    );
  });

  it('should mask phone numbers hiding middle 4 digits', () => {
    fc.assert(
      fc.property(
        fc.stringMatching(/^1[3-9]\d{9}$/),
        (phone) => {
          const masked = maskPhone(phone);
          
          return (
            masked.startsWith(phone.slice(0, 3)) &&
            masked.includes('****') &&
            masked.endsWith(phone.slice(-4))
          );
        }
      ),
      { numRuns: 100 }
    );
  });
});

/**
 * **Feature: frontend-web-application, Property 12: Chart Data Rendering Consistency**
 * **Validates: Requirements 12.1**
 */
describe('Property: Chart Data Rendering Consistency', () => {
  interface OHLCVBar {
    timestamp: number;
    open: number;
    high: number;
    low: number;
    close: number;
    volume: number;
  }

  const isValidOHLCV = (bar: OHLCVBar): boolean => {
    return (
      bar.high >= bar.open &&
      bar.high >= bar.close &&
      bar.low <= bar.open &&
      bar.low <= bar.close &&
      bar.high >= bar.low &&
      bar.volume >= 0
    );
  };

  const sortByTimestamp = (bars: OHLCVBar[]): OHLCVBar[] => {
    return [...bars].sort((a, b) => a.timestamp - b.timestamp);
  };

  it('should render OHLCV data in chronological order', () => {
    fc.assert(
      fc.property(
        fc.array(
          fc.record({
            timestamp: fc.integer({ min: 1609459200000, max: 1735689600000 }),
            open: fc.float({ min: 1, max: 1000, noNaN: true }),
            high: fc.float({ min: 1, max: 1000, noNaN: true }),
            low: fc.float({ min: 1, max: 1000, noNaN: true }),
            close: fc.float({ min: 1, max: 1000, noNaN: true }),
            volume: fc.float({ min: 0, max: 1000000, noNaN: true }),
          }),
          { minLength: 1, maxLength: 100 }
        ),
        (bars) => {
          const sorted = sortByTimestamp(bars);
          
          // 验证排序后是按时间升序
          for (let i = 1; i < sorted.length; i++) {
            if (sorted[i].timestamp < sorted[i - 1].timestamp) {
              return false;
            }
          }
          return true;
        }
      ),
      { numRuns: 100 }
    );
  });
});
```

### 测试配置

```typescript
// vitest.config.ts
import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import path from 'path';

export default defineConfig({
  plugins: [react()],
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: ['./tests/setup.ts'],
    include: ['tests/**/*.test.ts', 'tests/**/*.test.tsx'],
    coverage: {
      provider: 'v8',
      reporter: ['text', 'json', 'html'],
      exclude: ['node_modules/', 'tests/'],
    },
  },
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
});
```

### 测试覆盖率目标

| 模块 | 单元测试覆盖率 | 属性测试数量 |
|------|---------------|-------------|
| stores/ | > 80% | 3 |
| utils/ | > 90% | 5 |
| hooks/ | > 70% | 2 |
| components/ | > 60% | 2 |
| 总体 | > 70% | 12 |
