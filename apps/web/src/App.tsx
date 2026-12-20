import type { ReactNode } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { getToken } from "./api/client";
import { AppShell } from "./layout/AppShell";
import { ConflictPage } from "./pages/ConflictPage";
import { CreatePage } from "./pages/CreatePage";
import { ExportPage } from "./pages/ExportPage";
import { GeneratePage } from "./pages/GeneratePage";
import { LexiconPage } from "./pages/LexiconPage";
import { LibraryPage } from "./pages/LibraryPage";
import { LoginPage } from "./pages/LoginPage";
import { LyricsPage } from "./pages/LyricsPage";
import { MembersPage } from "./pages/MembersPage";
import { ModelsPage } from "./pages/ModelsPage";
import { NowPlayingPage } from "./pages/NowPlayingPage";
import { OfflineCachePage } from "./pages/OfflineCachePage";
import { PlaylistsPage } from "./pages/PlaylistsPage";
import { ProjectsPage } from "./pages/ProjectsPage";
import { SettingsPage } from "./pages/SettingsPage";
import { StudioPage } from "./pages/StudioPage";
import { SuggestPage } from "./pages/SuggestPage";
import { VersionsPage } from "./pages/VersionsPage";
import { applyListenTheme, readCachedListenTheme } from "./theme/listenTheme";

applyListenTheme(readCachedListenTheme());

function RequireAuth({ children }: { children: ReactNode }) {
  if (!getToken()) return <Navigate to="/login" replace />;
  return children;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          element={
            <RequireAuth>
              <AppShell />
            </RequireAuth>
          }
        >
          <Route path="/" element={<Navigate to="/projects" replace />} />
          <Route path="/projects" element={<ProjectsPage />} />
          <Route path="/lexicon" element={<LexiconPage />} />
          <Route path="/members" element={<MembersPage />} />
          <Route path="/studio" element={<StudioPage />} />
          <Route path="/library" element={<LibraryPage />} />
          <Route path="/offline" element={<OfflineCachePage />} />
          <Route path="/playlists" element={<PlaylistsPage />} />
          <Route path="/playlists/:playlistId" element={<PlaylistsPage />} />
          <Route path="/now-playing" element={<NowPlayingPage />} />
          <Route path="/generate" element={<GeneratePage />} />
          <Route path="/create" element={<CreatePage />} />
          <Route path="/lyrics" element={<LyricsPage />} />
          <Route path="/suggest" element={<SuggestPage />} />
          <Route path="/versions" element={<VersionsPage />} />
          <Route path="/export" element={<ExportPage />} />
          <Route path="/models" element={<ModelsPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="/conflict" element={<ConflictPage />} />
        </Route>
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
