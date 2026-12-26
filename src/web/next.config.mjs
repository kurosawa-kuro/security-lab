export default {
  poweredByHeader: false,
  async rewrites() {
    return [{ source: '/api/:path*', destination: (process.env.API_INTERNAL_ORIGIN || 'http://api:8000') + '/api/:path*' }];
  },
};
