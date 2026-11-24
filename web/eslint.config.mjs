import nextVitals from "eslint-config-next/core-web-vitals";
import nextTypeScript from "eslint-config-next/typescript";

const config = [...nextVitals, ...nextTypeScript, {
  rules: {
    "@next/next/no-location-assign-relative-destination": "off",
    "react-hooks/refs": "off",
    "react-hooks/set-state-in-effect": "off",
  },
}];

export default config;
