import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}

export function formatInr(amount: number): string {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(amount);
}

export function formatWeightKg(kg: number): string {
  return `${new Intl.NumberFormat('en-IN').format(kg)} kg`;
}

export function formatDistanceKm(km: number): string {
  return `${km.toFixed(1)} km`;
}
