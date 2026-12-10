# AI & Machine Learning Engine Documentation

## 1. Forecasting (`ml_engine/models/forecasting.py`)

- **Targets:** `revenue` and `sales` (quantity/units).
- **Aggregation:** Daily (`D`), Weekly (`W`), or Monthly (`M`) with zero-fill on continuous date ranges.
- **Validation Strategy:** Strict chronological train/test split (last 20%, minimum 2 periods) to prevent data leakage.
- **Candidate Models:** `MovingAverageBaseline`, `RidgeRegression` (`StandardScaler` + `Ridge`), and `RandomForestRegressor`. The model with the lowest test **RMSE** is selected, retrained on full history, and used to forecast future horizons with 95% residual intervals.
- **Evaluation Metrics:** MAE, RMSE, and R².
- **Limitations:** Requires at least 6 continuous periods; relies on time-indexed lag features and cannot anticipate unrecorded external events (e.g., sudden promotions or supply shocks).

## 2. Anomaly Detection (`ml_engine/models/anomaly.py`)

- Uses `IsolationForest` (for ≥ 8 periods) or z-score thresholding on daily revenue, sales, order volume, and product-level revenue.
- Outputs `anomaly_type`, `affected_metric`, `detected_value`, `expected_value`, `severity`, and `detection_date`. `HIGH`/`CRITICAL` anomalies automatically trigger `Alert` notifications.

## 3. Trend & Root Cause Analysis (`ml_engine/models/trends.py`, `root_cause.py`)

- Trend analysis computes linear slope, growth percentage, seasonal variation coefficient (when ≥ 6 periods exist), product half-period shifts, and repeat customer rate.
- Root cause analysis decomposes period-over-period revenue changes across `category`, `region`, and `product`, explicitly distinguishing observed segment variance/correlation from proven causation.

## 4. Recommendations & Grounded AI Assistant (`recommendations.py`, `assistant.py`)

- Recommendations are generated directly from computed KPIs, trends, anomalies, and root cause segments.
- The AI Assistant retrieves real computed analytics from the user's authorized dataset. When `LLM_API_KEY` is configured, it sends a strictly grounded JSON context; otherwise, it uses a deterministic grounded responder. It never executes LLM-generated SQL or invents numbers.
