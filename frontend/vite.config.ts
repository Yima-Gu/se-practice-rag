// 1. 从 'vite' 额外导入 loadEnv
import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

// 2. 将 'export default defineConfig({...})'
//    改成 'export default defineConfig(({ mode }) => { ... })'
export default defineConfig(({ mode }) => {
  // 3. 加载环境变量
  const env = loadEnv(mode, process.cwd(), '');

  // 4. 返回你的配置对象
  return {
    plugins: [react()],
    server: {
      port: 5173,
      // 5. 从 env 对象中读取 HOST
      host: env.HOST ?? "localhost"
    },
    preview: {
      port: 4173,
      // 6. 同样从 env 对象中读取
      host: env.HOST ?? "localhost"
    }
  };
});