import { createContext, useContext, useMemo, useState } from "react";

const PipelineContext = createContext(null);

export function PipelineProvider({ children }) {
  const [activeJobId, setActiveJobId] = useState(null);
  const [lastStatus, setLastStatus] = useState(null);

  const value = useMemo(
    () => ({
      activeJobId,
      setActiveJobId,
      lastStatus,
      setLastStatus,
    }),
    [activeJobId, lastStatus]
  );

  return <PipelineContext.Provider value={value}>{children}</PipelineContext.Provider>;
}

export function usePipeline() {
  const ctx = useContext(PipelineContext);
  if (!ctx) throw new Error("usePipeline must be used within PipelineProvider");
  return ctx;
}
