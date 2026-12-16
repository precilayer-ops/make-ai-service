module.exports = {
  apps: [
    {
      name: 'make-ai-service-pipl',
      script: 'server.py',
      interpreter: '.venv/bin/python',
      instances: 1,
      exec_mode: 'fork',
      autorestart: true,
      watch: false,
      max_memory_restart: '1G',
      env: {
        PORT: 4006,
        INSTANCE: 'pipl',
        INSTANCE_NAME: 'PIPL',
        ENVIRONMENT: 'production',
        NODE_ENV: 'production'
      }
    },
    {
      name: 'make-ai-service-ndcs',
      script: 'server.py',
      interpreter: '.venv/bin/python',
      instances: 1,
      exec_mode: 'fork',
      autorestart: true,
      watch: false,
      max_memory_restart: '1G',
      env: {
        PORT: 4007,
        INSTANCE: 'ndcs',
        INSTANCE_NAME: 'NDCS',
        ENVIRONMENT: 'production',
        NODE_ENV: 'production'
      }
    }
  ]
};
