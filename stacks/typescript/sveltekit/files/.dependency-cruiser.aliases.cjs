// Module aliases for dependency-cruiser (the architecture gate), in webpack resolve format.
const path = require("node:path");

module.exports = {
  resolve: { alias: { $lib: path.resolve(__dirname, "src/lib") } },
};
