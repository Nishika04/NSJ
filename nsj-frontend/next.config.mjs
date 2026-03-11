/** @type {import('next').NextConfig} */

import path from "path";
import { fileURLToPath } from "url";
const __dirname = path.dirname(fileURLToPath(import.meta.url));

/**
 * Next.js configuration for CloudFront deployment
 *
 * This config enables static site generation (SSG) which outputs HTML/CSS/JS files
 * that can be deployed to S3 and served via CloudFront CDN.
 *
 * Key Features:
 * - Static export: No server required, pure static files
 * - Optimized for CDN distribution
 * - Security headers disabled (configured at CloudFront level)
 */
const nextConfig = {
  // Enable static export - generates static HTML files in /out directory
  // This is REQUIRED for CloudFront deployment (no Node.js server needed)
  // Remove this line if you need server-side features like:
  // - getServerSideProps, API routes, middleware, ISR
  output: "export",

  // Disable Next.js image optimization for static export
  // CloudFront can handle image optimization via Lambda@Edge if needed
  images: {
    unoptimized: true,
  },

  // Enable React strict mode for better development warnings
  reactStrictMode: true,

  // Remove X-Powered-By header for security
  poweredByHeader: false,

  // Force Next.js to treat this folder as the workspace root even if other lockfiles exist
  outputFileTracingRoot: path.resolve(__dirname),
};

export default nextConfig;
