const host = "doc-manager-api"

console.log(`Connecting to API host: ${host}`);

const apiProxy = {
  target: `http://${host}:8000`,
  secure: false,
  changeOrigin: true,
};
module.exports = {
  "/api/agent/sessions": require("./agent.proxy.cjs"),
  "/documents": {
    ...apiProxy,
    bypass(request) {
      if (request.headers.accept?.includes("text/html")) return "/index.html";
      return undefined;
    },
  },
  "/documents/*/preview": apiProxy,
  "/parsing_statuses": apiProxy,
  "/graph_statuses": apiProxy,
  "/visualize_graph": {
    target: "http://graph_api:8002",
    changeOrigin: true,
  },
};
