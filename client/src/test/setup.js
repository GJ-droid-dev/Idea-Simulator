import '@testing-library/jest-dom/vitest';
import { cleanup } from '@testing-library/react';
import { afterEach } from 'vitest';

// Each test gets a fresh document. Without this a component rendered in one test is
// still in the DOM for the next, and a getByText that should fail quietly passes.
afterEach(cleanup);
