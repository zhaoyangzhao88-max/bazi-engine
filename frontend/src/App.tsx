import { useState } from "react";
import { IntakeForm } from "./components/IntakeForm";
import { InferenceDashboard } from "./pages/InferenceDashboard";
import { runInference } from "./api/client";
import type {
  BaziInferenceResponse,
  BaziIntakePayload,
} from "./types/api";

type AppState = "INPUT" | "DASHBOARD";

function App() {
  const [appState, setAppState] = useState<AppState>("INPUT");
  const [userName, setUserName] = useState("");
  const [formData, setFormData] = useState<Record<string, unknown> | null>(
    null,
  );

  const [isInferring, setIsInferring] = useState(false);
  const [inferenceError, setInferenceError] = useState<string | null>(null);
  const [inferenceData, setInferenceData] =
    useState<BaziInferenceResponse | null>(null);

  const handleStartSubmit = async (
    name: string,
    rawData: Record<string, unknown>,
  ) => {
    setUserName(name);
    setFormData(rawData);
    setIsInferring(true);
    setInferenceError(null);
    setInferenceData(null);

    try {
      const payload: BaziIntakePayload = {
        name: rawData.name as string,
        gender: rawData.gender as "male" | "female",
        birth_year: rawData.birth_year as number,
        birth_month: rawData.birth_month as number,
        birth_day: rawData.birth_day as number,
        birth_hour: rawData.birth_hour as number,
        birth_minute: rawData.birth_minute as number,
        birthPlace: (rawData.birthPlace as string) ?? "",
      };

      const res = await runInference(payload);
      setInferenceData(res);
      setAppState("DASHBOARD");
    } catch (err: unknown) {
      setInferenceError(
        err instanceof Error ? err.message : "推理服务异常，请稍后重试",
      );
    } finally {
      setIsInferring(false);
    }
  };

  const handleReset = () => {
    setAppState("INPUT");
    setFormData(null);
    setUserName("");
    setInferenceData(null);
    setInferenceError(null);
  };

  // Loading screen
  if (isInferring) {
    return (
      <div className="min-h-screen bg-[#0f0f1a] flex flex-col items-center justify-center select-none">
        <div className="relative w-28 h-28 mb-10">
          <div className="absolute inset-0 rounded-full border-[3px] border-transparent border-t-amber-400/80 animate-spin" />
          <div
            className="absolute inset-2 rounded-full border-[3px] border-transparent border-r-amber-600/60 animate-spin"
            style={{
              animationDuration: "1.8s",
              animationDirection: "reverse",
            }}
          />
          <div
            className="absolute inset-5 rounded-full border-[3px] border-transparent border-b-amber-800/50 animate-spin"
            style={{ animationDuration: "2.5s" }}
          />
          <div className="absolute inset-0 flex items-center justify-center">
            <span className="text-4xl opacity-70">&#9775;</span>
          </div>
        </div>
        <h2 className="text-xl font-serif tracking-[0.25em] text-amber-200/90 mb-3">
          命运引擎推算中，请屏息凝神...
        </h2>
        <div className="flex items-center space-x-2 text-xs text-slate-600 font-mono">
          <span className="w-1.5 h-1.5 rounded-full bg-amber-500/60 animate-pulse" />
          <span>正在调用天体数据总线</span>
          <span className="inline-flex overflow-hidden ml-1">
            <span className="animate-bounce [animation-delay:0ms]">.</span>
            <span className="animate-bounce [animation-delay:150ms]">.</span>
            <span className="animate-bounce [animation-delay:300ms]">.</span>
          </span>
        </div>
      </div>
    );
  }

  // Input form
  if (appState === "INPUT") {
    return (
      <>
        {inferenceError && (
          <div className="fixed top-0 left-0 right-0 z-50 bg-red-50/95 border-b-2 border-red-200 text-red-800 px-6 py-3.5 text-sm text-center font-medium shadow-lg backdrop-blur-sm">
            <span className="mr-2">!</span>
            {inferenceError}
            <button
              onClick={() => setInferenceError(null)}
              className="ml-4 text-red-400 hover:text-red-600 underline underline-offset-2"
            >
              关闭
            </button>
          </div>
        )}
        <IntakeForm onSubmitStart={handleStartSubmit} />
      </>
    );
  }

  // Dashboard
  return (
    <div className="relative bg-[#fdfbf7] min-h-screen">
      <button
        onClick={handleReset}
        className="fixed bottom-6 right-6 bg-white hover:bg-amber-50 text-[#9c2d24] border border-[#9c2d24] font-serif font-bold py-2.5 px-5 rounded-full shadow-lg z-50 transition-all flex items-center text-sm print:hidden"
      >
        重新输入生辰
      </button>
      <InferenceDashboard
        inputData={formData}
        userName={userName}
        resultData={inferenceData}
      />
    </div>
  );
}

export default App;
