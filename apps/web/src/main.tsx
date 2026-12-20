import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./styles/tokens.css";
import "./styles/wave13.css";
import "./layout/AppShell.css";
import App from "./App";
import { DesktopApiGate } from "./desktop/DesktopApiGate";
import { setupDesktopMediaBridge, setupMediaSession } from "./desktop/mediaBridge";

setupMediaSession();
void setupDesktopMediaBridge();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <DesktopApiGate>
      <App />
    </DesktopApiGate>
  </StrictMode>,
);
