import { ApiError } from './useApiQuery'
import { retryDelay, shouldRetry } from './queryClient'

test('retries a 503 (database waking up) a few times', () => {
  expect(shouldRetry(0, new ApiError(503, 'Database unavailable'))).toBe(true)
  expect(shouldRetry(2, new ApiError(503, 'Database unavailable'))).toBe(true)
  expect(shouldRetry(3, new ApiError(503, 'Database unavailable'))).toBe(false)
})

test('retries a network failure only once, so a dead API errors quickly', () => {
  expect(shouldRetry(0, new TypeError('network down'))).toBe(true)
  expect(shouldRetry(1, new TypeError('network down'))).toBe(false)
})

test('does not retry client errors like 404 or 422', () => {
  expect(shouldRetry(0, new ApiError(404, 'Consultant not found'))).toBe(false)
  expect(shouldRetry(0, new ApiError(422, 'bad'))).toBe(false)
})

test('network retry is quick, 503 retries back off', () => {
  expect(retryDelay(0, new TypeError('network down'))).toBeLessThanOrEqual(500)
  const first = retryDelay(0, new ApiError(503, 'x'))
  expect(retryDelay(1, new ApiError(503, 'x'))).toBeGreaterThan(first)
})
