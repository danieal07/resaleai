// Currency conversion utility
// Exchange rate: 1 USD ≈ 84 INR (approximate)
const USD_TO_INR = 84

/**
 * Convert USD amount to INR and format with ₹ symbol
 * Uses Indian number formatting (e.g., ₹57,120)
 */
export function toINR(usdAmount) {
  if (usdAmount == null || isNaN(usdAmount)) return '₹—'
  const inr = Math.round(Number(usdAmount) * USD_TO_INR)
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(inr)
}

/**
 * Format a raw INR number with ₹ symbol
 */
export function formatINR(inrAmount) {
  if (inrAmount == null || isNaN(inrAmount)) return '₹—'
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(Math.round(inrAmount))
}
