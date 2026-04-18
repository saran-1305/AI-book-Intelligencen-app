import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  /* config options here */
  allowedDevOrigins: ['172.17.112.1', 'localhost'], // Allow HMR websocket cross-origin connection
};

export default nextConfig;
