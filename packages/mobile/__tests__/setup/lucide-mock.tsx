import React from 'react';

function createIcon(name: string) {
  const Icon = ({ size, color, testID, ...props }: any) =>
    React.createElement('Icon', { testID: testID || `icon-${name.toLowerCase()}`, name, size, color, ...props });
  Icon.displayName = name;
  return Icon;
}

export const PieChart = createIcon('PieChart');
export const Zap = createIcon('Zap');
export const BarChart2 = createIcon('BarChart2');
export const FlaskConical = createIcon('FlaskConical');
export const Menu = createIcon('Menu');
export const Plus = createIcon('Plus');
export const ChevronRight = createIcon('ChevronRight');
export const Check = createIcon('Check');
export const AlertTriangle = createIcon('AlertTriangle');
export const ChevronDown = createIcon('ChevronDown');
export const ChevronUp = createIcon('ChevronUp');
export const ArrowUpRight = createIcon('ArrowUpRight');
export const ArrowDownRight = createIcon('ArrowDownRight');
export const X = createIcon('X');
export const TrendingUp = createIcon('TrendingUp');
export const TrendingDown = createIcon('TrendingDown');
export const Wallet = createIcon('Wallet');
export const RefreshCw = createIcon('RefreshCw');
export const AlertCircle = createIcon('AlertCircle');
export const Shield = createIcon('Shield');
export const CheckCircle2 = createIcon('CheckCircle2');
export const Fingerprint = createIcon('Fingerprint');
export const Lock = createIcon('Lock');
export const Globe = createIcon('Globe');
export const User = createIcon('User');
export const LogOut = createIcon('LogOut');
export const Play = createIcon('Play');

export default {
  PieChart,
  Zap,
  BarChart2,
  FlaskConical,
  Menu,
  Plus,
  ChevronRight,
  Check,
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  ArrowUpRight,
  ArrowDownRight,
  X,
  TrendingUp,
  TrendingDown,
  Wallet,
  RefreshCw,
  AlertCircle,
  Shield,
  CheckCircle2,
  Fingerprint,
  Lock,
  Globe,
  User,
  LogOut,
  Play,
};
