import { fireEvent, render, screen } from '@testing-library/react';
import { DollarSign } from 'lucide-react';
import { money } from '../api';
import type { Spend, Week } from '../types';
import SpendChart from './SpendChart';
import StatsCard from './StatsCard';
import { TooltipProvider } from './Tooltip';
import WeekChart from './WeekChart';

test('money formats like the backend', () => {
  expect(money(1205.32)).toBe('$1,205.32');
  expect(money(-12)).toBe('-$12.00');
  expect(money(null)).toBe('-');
});

test('StatsCard shows title, value and change', () => {
  render(<StatsCard title="Free cash / month" value="$1,205.32" change="after bills" icon={DollarSign} gradient="from-emerald-500 to-teal-600" />);
  expect(screen.getByText('Free cash / month')).toBeInTheDocument();
  expect(screen.getByRole('heading', { name: '$1,205.32' })).toBeInTheDocument();
  expect(screen.getByText('after bills')).toBeInTheDocument();
});

const week: Week = {
  note: '0 of 4 workouts done this week.',
  ticks: [{ label: '6am', left: 0 }, { label: '12am', left: 100 }],
  legend: [{ series: 'school', label: 'School' }, { series: 'work', label: 'Work' }],
  rows: [
    { date: '2026-12-01', day: 'Tue', is_today: true, workout_status: 'skipped', segments: [
      { series: 'school', label: 'School', time: '7:30am-12:45pm', left: 8.3, width: 29.2 },
      { series: 'work', label: 'Work', time: '5pm-10:45pm', left: 61.1, width: 31.9 },
    ] },
  ],
};

test('WeekChart: legend, keyboard-reachable blocks, skipped marker, table view', () => {
  render(<TooltipProvider><WeekChart week={week} /></TooltipProvider>);
  expect(screen.getAllByText('Work').length).toBeGreaterThan(0);
  const block = screen.getByLabelText('Tue · Work: 5pm-10:45pm');
  fireEvent.focus(block);
  expect(screen.getByRole('tooltip')).toHaveTextContent('5pm-10:45pm');
  expect(screen.getByLabelText('workout skipped')).toBeInTheDocument();
  fireEvent.click(screen.getByText('View as table'));
  expect(screen.getByRole('table')).toHaveTextContent('7:30am-12:45pm');
});

test('SpendChart labels over-budget days and has a table', () => {
  const spend: Spend = {
    daily_limit: 10, limit_pos: 50,
    days: [
      { day: 'Mon', date: '2026-11-30', amount: 18.5, future: false, is_today: false, height: 90, over: true },
      { day: 'Tue', date: '2026-12-01', amount: 0, future: false, is_today: true, height: 0, over: false },
    ],
  };
  render(<TooltipProvider><SpendChart spend={spend} /></TooltipProvider>);
  expect(screen.getByText('$18.50 over')).toBeInTheDocument();
  expect(screen.getByText('daily budget $10.00')).toBeInTheDocument();
  fireEvent.click(screen.getByText('View as table'));
  expect(screen.getByRole('table')).toHaveTextContent('(over)');
});
