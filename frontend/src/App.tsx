import { useState, useCallback, useEffect } from "react";
import SessionPage from "./components/SessionPage";
import ChatPage from "./components/ChatPage";

export default function App() {
  const [activeId, setActiveId] = useState<string | null>(null);
  const [mobileView, setMobileView] = useState<"list" | "chat">("list");

  // 检测是否为窄屏（手机）
  const [isMobile, setIsMobile] = useState(window.innerWidth < 768);

  useEffect(() => {
    const onResize = () => setIsMobile(window.innerWidth < 768);
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);

  const openChat = useCallback((id: string) => {
    setActiveId(id);
    if (isMobile) setMobileView("chat");
  }, [isMobile]);

  const goBack = useCallback(() => {
    if (isMobile) setMobileView("list");
  }, [isMobile]);

  // 手机：两页切换；平板/电脑：左右并排
  const showSession = isMobile ? mobileView === "list" : true;
  const showChat = isMobile ? mobileView === "chat" : true;

  return (
    <div className="app-layout">
      <div className={`panel-session${showSession ? " show" : ""}`}>
        <SessionPage onSelect={openChat} />
      </div>
      <div className={`panel-chat${showChat ? " show" : ""}`}>
        <ChatPage sessionId={activeId} onBack={goBack} />
      </div>
    </div>
  );
}
