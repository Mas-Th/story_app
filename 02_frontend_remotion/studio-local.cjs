// Remotion 4.0.550 exposes IPv4 selection but no CLI loopback option.
// Override only the Studio process, leaving render and build commands alone.
const {RenderInternals} = require('@remotion/renderer');
const host = '127.0.0.1';
const config = {...RenderInternals.getPortConfig(true), host, hostsToTry: [host]};
RenderInternals.getPortConfig = () => config;
if (RenderInternals.getPortConfig(true).host !== host) {
  throw new Error('Cannot bind Studio to loopback');
}
