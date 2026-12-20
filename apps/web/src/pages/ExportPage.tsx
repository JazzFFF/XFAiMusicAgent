import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { exportProject, previewExport } from "../api/client";
import { getCodecs, type CodecsStatus } from "../api/convert";
import { getProjectId } from "../state/session";

export function ExportPage() {
  const pid = getProjectId();
  const [err, setErr] = useState("");
  const [manifest, setManifest] = useState<
    { file: string; status: string; note?: string | null; checksum?: string }[]
  >([]);
  const [packing, setPacking] = useState(false);
  const [codecs, setCodecs] = useState<CodecsStatus | null>(null);
  const [exportFormat, setExportFormat] = useState("");
  const [exportBitrate, setExportBitrate] = useState("");

  useEffect(() => {
    if (!pid) return;
    void previewExport(pid)
      .then((r) => {
        setManifest(r.manifest);
        setExportFormat((r as { export_format?: string }).export_format || "");
        setExportBitrate((r as { export_bitrate?: string }).export_bitrate || "");
      })
      .catch((e: Error) => setErr(e.message));
    void getCodecs()
      .then(setCodecs)
      .catch(() => setCodecs(null));
  }, [pid]);

  async function onExport() {
    if (!pid) return setErr("请先打开工程");
    setPacking(true);
    setErr("");
    try {
      const blob = await exportProject(pid);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `project_${pid}_daw_pack.zip`;
      a.click();
      URL.revokeObjectURL(url);
      const prev = await previewExport(pid);
      setManifest(prev.manifest);
      setExportFormat((prev as { export_format?: string }).export_format || "");
      setExportBitrate((prev as { export_bitrate?: string }).export_bitrate || "");
    } catch (e) {
      setErr(e instanceof Error ? e.message : "导出失败");
    } finally {
      setPacking(false);
    }
  }

  const missing = manifest.filter((m) => m.status === "missing").length;
  const mp3Ready = codecs?.mp3_encode === true;
  const flacReady = codecs?.flac_encode === true;
  const wantFlac = /flac/i.test(exportFormat);
  const mp3Note = manifest.find((m) => m.file.endsWith(".mp3"));
  const flacNote = manifest.find((m) => m.file.endsWith(".flac"));
  const bitrates = codecs?.bitrates_mp3?.length ? codecs.bitrates_mp3.join(" / ") : "192k / 320k";

  return (
    <div className="panel" data-testid="export-page">
      <div className="row">
        <Link to="/studio" className="btn ghost">
          ← 制作台
        </Link>
        <h1 style={{ margin: 0 }}>导出</h1>
      </div>
      <p className="sub">真实资产清单 · missing 诚实标注 · flac/mp3 仅 ffmpeg 真转码</p>
      <div className="demo-banner" data-testid="export-codecs">
        {codecs
          ? [
              codecs.ffmpeg ? "ffmpeg ok" : "无 ffmpeg",
              codecs.mp3_encode ? "mp3_encode=true" : "mp3 不可用",
              codecs.flac_encode ? "flac_encode=true" : "flac 不可用",
              exportFormat ? `格式 ${exportFormat}` : "",
              exportBitrate ? `码率 ${exportBitrate}` : "",
              `可选 ${bitrates}`,
            ]
              .filter(Boolean)
              .join(" · ")
          : "codecs 探测中…"}
        {missing ? ` · 当前 ${missing} 项 missing` : ""}
      </div>
      {!mp3Ready ? (
        <p className="err" data-testid="export-mp3-unavailable">
          EXPORT_MP3_UNAVAILABLE · 设置要求 mp3 时将诚实失败，不会改后缀假文件
        </p>
      ) : null}
      {wantFlac && !flacReady ? (
        <p className="err" data-testid="export-flac-unavailable">
          EXPORT_FLAC_UNAVAILABLE · 本机暂无 flac 编码器；请安装 ffmpeg flac 或改用 WAV/MP3
        </p>
      ) : null}
      {mp3Note ? (
        <p className="sub" data-testid="export-mp3-status">
          master.mp3 · {mp3Note.status}
          {mp3Note.note ? ` · ${mp3Note.note}` : ""}
        </p>
      ) : null}
      {flacNote ? (
        <p className="sub" data-testid="export-flac-status">
          master.flac · {flacNote.status}
          {flacNote.note ? ` · ${flacNote.note}` : ""}
        </p>
      ) : null}

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>文件</th>
              <th>状态</th>
              <th>说明</th>
            </tr>
          </thead>
          <tbody>
            {manifest.map((m, i) => (
              <tr key={m.file}>
                <td>{i + 1}</td>
                <td>
                  <code>{m.file}</code>
                </td>
                <td>
                  <span className={`tag ${m.status === "ready" ? "ok" : "warn"}`}>
                    {m.status}
                  </span>
                </td>
                <td className="sub" style={{ margin: 0 }}>
                  {m.note || (m.checksum ? m.checksum.slice(0, 12) : "—")}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {packing ? (
        <div className="card" style={{ marginTop: 12, borderColor: "var(--accent)" }}>
          <h3>打包中…</h3>
          <div className="progress">
            <i style={{ width: "70%" }} />
          </div>
        </div>
      ) : null}

      <div className="row" style={{ marginTop: 12, marginBottom: 0 }}>
        <button
          type="button"
          className="btn primary"
          data-testid="export-pack"
          disabled={packing || (wantFlac && !flacReady)}
          onClick={() => void onExport()}
        >
          {packing ? "打包中…" : "打包并下载"}
        </button>
        <button
          type="button"
          className="btn"
          onClick={() =>
            pid &&
            void previewExport(pid)
              .then((r) => {
                setManifest(r.manifest);
                setExportFormat((r as { export_format?: string }).export_format || "");
                setExportBitrate((r as { export_bitrate?: string }).export_bitrate || "");
              })
              .catch((e: Error) => setErr(e.message))
          }
        >
          刷新清单
        </button>
        <Link to="/settings" className="btn ghost">
          改格式/码率
        </Link>
        <Link to="/studio" className="btn ghost">
          返回
        </Link>
      </div>
      {err ? (
        <p className="err" data-testid="export-error">
          {err}
        </p>
      ) : null}
    </div>
  );
}
