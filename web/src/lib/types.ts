export interface User {
  id: string;
  email: string;
}

export interface AccessTokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export type AccountType = "checking" | "savings" | "credit" | "investment" | "loan" | "cash";

export interface Account {
  id: string;
  name: string;
  type: AccountType;
  currency: string;
  current_balance_minor: number;
}

export interface Category {
  id: string;
  name: string;
  parent_id: string | null;
}

export interface Transaction {
  id: string;
  account_id: string;
  category_id: string | null;
  merchant_name: string;
  description: string | null;
  amount_minor: number;
  currency: string;
  txn_date: string;
  pending: boolean;
}

export type InstitutionStatus = "active" | "error" | "revoked";

export interface Institution {
  id: string;
  name: string;
  status: InstitutionStatus;
}

export interface Budget {
  id: string;
  category_id: string;
  month: string;
  amount_minor: number;
}

export interface BudgetActual {
  category_id: string;
  category_name: string;
  budgeted_minor: number;
  actual_minor: number;
}

export interface Goal {
  id: string;
  name: string;
  target_amount_minor: number;
  current_amount_minor: number;
  target_date: string | null;
}

export interface Security {
  id: string;
  symbol: string;
  name: string;
  latest_price_minor: number | null;
  latest_price_at: string | null;
}

export interface Holding {
  id: string;
  account_id: string;
  quantity: number;
  cost_basis_minor: number;
  security: Security;
}

export interface WatchlistItem {
  id: string;
  security: Security;
}

export interface NetWorthSnapshot {
  id: string;
  snapshot_date: string;
  assets_minor: number;
  liabilities_minor: number;
  net_worth_minor: number;
}

export type AlertType = "duplicate_charge" | "spend_spike" | "subscription_price_increase" | "budget_exceeded";
export type AlertSeverity = "info" | "warning" | "critical";

export interface Alert {
  id: string;
  alert_type: AlertType;
  severity: AlertSeverity;
  title: string;
  detail: string;
  related_transaction_id: string | null;
  read_at: string | null;
  created_at: string;
}
