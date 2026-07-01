"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { mockCandidateAnswer, sleep } from "@/lib/mockInterview";
import { mockProctorEvents, speechChunks } from "@/lib/mockVideoProctor";
import type { Interview, Message } from "@/lib/types";
import { useConversationSpeech } from "@/hooks/useConversationSpeech";
import { useRecorderTranscribe } from "@/hooks/useRecorderTranscribe";
import { useMediaStream } from "@/hooks/useMediaStream";
import { useScreenShare } from "@/hooks/useScreenShare";
import { RECRUITER_NAME } from "@/components/meet/RecruiterPresenter";
import type { RecruiterPresenterHandle } from "@/components/meet/RecruiterPresenter";
import { InterviewStage } from "@/components/meet/InterviewStage";
import { MediaControlBar } from "@/components/meet/MediaControlBar";
import { IconMic, IconMicOff } from "@/components/icons/MeetIcons";

type Props = {
  interview: Interview;
  interviewId: number;
  candidateName?: string;
  simulating: boolean;
  autoStart?: boolean;
  onUpdate: (i: Interview, messages: Message[]) => void;
  onError: (msg: string) => void;
  onSimulatingChange: (v: boolean) => void;
};

export function VideoInterviewRoom({
  interview,
  interviewId,
  candidateName = "You",
  simulating,
  autoStart = false,
  onUpdate,
  onError,
  onSimulatingChange,
}: Props) {
  const [answer, setAnswer] = useState("");
  const [sending, setSending] = useState(false);
  const [livePartial, setLivePartial] = useState<string | null>(null);
  const [alerts, setAlerts] = useState<string[]>([]);
  const [transcriptOpen, setTranscriptOpen] = useState(true);
  const [aiSpeaking, setAiSpeaking] = useState(false);
  const [voiceArmed, setVoiceArmed] = useState(false);
  const [started, setStarted] = useState(false);
  const [voiceError, setVoiceError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const autoStarted = useRef(false);
  const lastSpokenIndex = useRef(-1);
  const speakingRef = useRef(false);
  const recruiterRef = useRef<RecruiterPresenterHandle>(null);

  const media = useMediaStream({ autoStart: true });
  const screen = useScreenShare();
  const messages = interview.messages;
  const completed = interview.status === "completed";
  const vs = interview.video_session;

  const messagesRef = useRef(messages);
  messagesRef.current = messages;

  const submitSpeech = useCallback(
    async (text: string, proctorProfile: "clean" | "cheater" | "screen_cheat" = "clean") => {
      const trimmed = text.trim();
      if (!trimmed || sending || completed) return;
      setSending(true);
      setLivePartial(null);
      onError("");
      try {
        const chunks = speechChunks(trimmed);
        for (let i = 0; i < chunks.length; i++) {
          setLivePartial(chunks.slice(0, i + 1).join(" "));
          await sleep(280);
        }
        setLivePartial(null);

        const proctor_events =
          proctorProfile === "clean" ? undefined : mockProctorEvents(proctorProfile);
        if (proctor_events?.length) {
          setAlerts((a) =>
            [...proctor_events.map((e) => `${e.type}: ${e.detail}`), ...a].slice(0, 4),
          );
        }

        const res = await api.answer(interviewId, trimmed, "speech", proctor_events);
        setAnswer("");
        if (res.completed && res.result) {
          onUpdate(res.result, res.result.messages);
        } else {
          const refreshed = await api.getInterview(interviewId);
          onUpdate(refreshed, refreshed.messages);
        }
      } catch (e) {
        onError(e instanceof ApiError ? e.message : "Could not submit answer.");
      } finally {
        setSending(false);
      }
    },
    [completed, interviewId, onError, onUpdate, sending],
  );

  const submitSpeechRef = useRef(submitSpeech);
  submitSpeechRef.current = submitSpeech;

  // Web Speech (browser captions) is unreliable/region-blocked, so we keep it
  // inert and use local voice-activity detection + server transcription as the
  // single, consistent voice path. This guarantees the mic pulse works locally.
  const conversation = useConversationSpeech({
    enabled: false,
    paused: true,
    onPartial: (text) => setLivePartial(text || null),
    onUtterance: (text) => {
      void submitSpeechRef.current(text, "clean");
    },
  });

  // Hands-free capture: local VAD detects speech (pulse works offline) and sends
  // audio for server transcription.
  const serverVoiceMode = started && voiceArmed && !completed && !simulating;

  const recorder = useRecorderTranscribe({
    streamRef: media.streamRef,
    onTranscript: (text) => {
      setVoiceError(null);
      void submitSpeechRef.current(text, "clean");
    },
    onError: (msg) => {
      setVoiceError(msg);
      onError(msg);
    },
    auto: serverVoiceMode,
    paused: aiSpeaking || sending,
  });

  const pendingQuestion = [...messages]
    .reverse()
    .find((m) => m.role === "ai" && m.criterion && !messages.some(
      (c) => c.role === "candidate" && c.criterion === m.criterion,
    ));

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, livePartial]);

  // Speak every AI message we haven't voiced yet, in order. Guarded so the
  // greeting and follow-ups never overlap. Reads messages from a ref so it stays
  // stable and never re-fires mid-utterance.
  const speakPending = useCallback(async () => {
    if (completed || simulating || speakingRef.current) return;
    speakingRef.current = true;
    try {
      const msgs = messagesRef.current;
      for (let i = lastSpokenIndex.current + 1; i < msgs.length; i++) {
        lastSpokenIndex.current = i;
        const m = msgs[i];
        if (m.role === "ai") {
          await recruiterRef.current?.speak(m.content);
        }
      }
    } finally {
      speakingRef.current = false;
    }
  }, [completed, simulating]);

  // After the interview is started (user gesture), voice any new AI messages.
  useEffect(() => {
    if (!started || completed || simulating) return;
    void speakPending();
  }, [started, messages, completed, simulating, speakPending]);

  // The "Start interview" gesture: unlocks media autoplay, plays the greeting
  // lip-sync video, and arms the microphone for hands-free answering.
  const handleStart = useCallback(async () => {
    if (started) return;
    setStarted(true);
    setVoiceArmed(true);
    await speakPending();
  }, [started, speakPending]);

  async function runAutoInterview() {
    if (simulating || completed) return;
    setStarted(true);
    onSimulatingChange(true);
    onError("");
    try {
      let current = interview;
      let proctorMode: "clean" | "cheater" | "screen_cheat" = "clean";

      while (current.status !== "completed") {
        const answered = new Set(
          current.messages.filter((m) => m.role === "candidate" && m.criterion).map((m) => m.criterion),
        );
        const pendingAi = [...current.messages]
          .reverse()
          .find((m) => m.role === "ai" && m.criterion && !answered.has(m.criterion));
        if (!pendingAi) break;

        const qIdx = current.messages.indexOf(pendingAi);
        if (qIdx > lastSpokenIndex.current) {
          lastSpokenIndex.current = qIdx;
          await recruiterRef.current?.speak(pendingAi.content);
        } else if (aiSpeaking) {
          await new Promise<void>((r) => {
            const id = window.setInterval(() => {
              if (!aiSpeaking) {
                window.clearInterval(id);
                r();
              }
            }, 100);
          });
        }

        const text = mockCandidateAnswer(pendingAi.criterion, pendingAi.content);
        if (current.current_index === 1) proctorMode = "screen_cheat";
        await submitSpeech(text, proctorMode);
        current = await api.getInterview(interviewId);
        onUpdate(current, current.messages);
        await sleep(600);
      }
    } finally {
      onSimulatingChange(false);
    }
  }

  useEffect(() => {
    if (!autoStart || autoStarted.current || completed || simulating) return;
    autoStarted.current = true;
    void runAutoInterview();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoStart, completed, interview.id]);

  return (
    <div className="flex min-h-0 flex-1 flex-col lg:flex-row">
      {/* Video stage */}
      <div className="relative flex min-h-[45vh] flex-1 flex-col lg:min-h-0">
        <div className="relative min-h-[45vh] flex-1 lg:min-h-0">
          <InterviewStage
            candidateName={candidateName}
            media={media}
            screen={screen}
            recruiterRef={recruiterRef}
            onRecruiterSpeakingChange={setAiSpeaking}
            dailyRoomUrl={vs?.daily_room_url}
          />

          {media.error && (
            <div className="absolute left-4 top-4 max-w-sm rounded-lg bg-amber-900/90 px-3 py-2 text-xs text-amber-100">
              {media.error}
              <button type="button" className="ml-2 underline" onClick={() => void media.start()}>
                Retry
              </button>
            </div>
          )}

          {pendingQuestion && (
            <div className="absolute left-4 top-4 max-w-md rounded-xl bg-black/60 px-4 py-3 backdrop-blur-sm lg:hidden">
              <p className="text-[10px] font-semibold uppercase tracking-wide text-[#8ab4f8]">
                {pendingQuestion.criterion}
              </p>
              <p className="mt-1 text-sm text-white">{pendingQuestion.content}</p>
            </div>
          )}

          <div className="absolute bottom-6 left-1/2 z-10 -translate-x-1/2">
            <MediaControlBar
              variant="floating"
              videoEnabled={media.videoEnabled}
              audioEnabled={media.audioEnabled}
              onToggleVideo={media.toggleVideo}
              onToggleAudio={media.toggleAudio}
              screenSharing={screen.sharing}
              onToggleScreen={() => void screen.toggle()}
            />
          </div>

          {!started && !completed && (
            <div className="absolute inset-0 z-20 flex flex-col items-center justify-center bg-black/70 backdrop-blur-sm">
              <div className="max-w-md px-6 text-center">
                <h2 className="text-xl font-semibold text-white">
                  Ready to meet {RECRUITER_NAME}?
                </h2>
                <p className="mt-2 text-sm text-[#c4c7c5]">
                  {RECRUITER_NAME} will greet you on camera, then ask each question out loud.
                  Just answer by speaking — your voice is transcribed into the chat automatically.
                </p>
                <button
                  type="button"
                  onClick={() => void handleStart()}
                  className="mt-6 inline-flex items-center gap-2 rounded-full bg-[#8ab4f8] px-7 py-3 text-sm font-semibold text-[#202124] transition hover:bg-[#a7c7fb]"
                >
                  <IconMic className="h-4 w-4" />
                  Start interview
                </button>
                <p className="mt-3 text-xs text-[#9aa0a6]">
                  This enables your microphone and {RECRUITER_NAME}&apos;s voice.
                </p>
              </div>
            </div>
          )}
        </div>

        <div className="flex items-center justify-between border-t border-[#3c4043] bg-[#171717] px-4 py-2 text-[11px] text-[#9aa0a6] lg:hidden">
          <span>Room {vs?.room_id ?? "—"}</span>
          <button
            type="button"
            className="text-[#8ab4f8]"
            onClick={() => setTranscriptOpen((v) => !v)}
          >
            {transcriptOpen ? "Hide chat" : "Show chat"}
          </button>
        </div>
      </div>

      {/* Transcript sidebar */}
      <aside
        className={`flex w-full flex-col border-[#3c4043] bg-[#292a2d] lg:w-[min(420px,38vw)] lg:border-l ${
          transcriptOpen ? "max-h-[50vh] lg:max-h-none" : "hidden lg:flex"
        }`}
      >
        <div className="border-b border-[#3c4043] px-4 py-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-medium text-[#e8eaed]">Interview</h2>
            <span className="rounded-full bg-emerald-900/50 px-2 py-0.5 text-[10px] text-emerald-300">
              Live
            </span>
          </div>
          {pendingQuestion && (
            <div className="mt-3 hidden rounded-lg bg-[#3c4043]/80 p-3 lg:block">
              <p className="text-[10px] font-semibold uppercase tracking-wide text-[#8ab4f8]">
                Current question · {pendingQuestion.criterion}
              </p>
              <p className="mt-1 text-sm leading-relaxed text-[#e8eaed]">{pendingQuestion.content}</p>
            </div>
          )}
        </div>

        <div className="flex-1 space-y-3 overflow-y-auto p-4">
          {messages.map((m, i) => (
            <TranscriptBubble key={i} message={m} />
          ))}
          {/* Only show activity in the chat while actually talking or processing. */}
          {livePartial && !recorder.recording && !recorder.transcribing && (
            <div className="flex justify-end">
              <div className="max-w-[90%] rounded-2xl bg-[#8ab4f8]/15 px-3 py-2 text-sm text-[#cdd9f0]">
                <div className="mb-1 flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wide text-rose-300">
                  <MicPulse tone="rose" /> Speaking
                </div>
                <span className="italic">{livePartial}</span>
              </div>
            </div>
          )}
          {(recorder.recording || recorder.transcribing) && (
            <div className="flex justify-end">
              <div className="max-w-[90%] rounded-2xl bg-[#8ab4f8]/15 px-3 py-2 text-sm text-[#cdd9f0]">
                <div
                  className={`mb-1 flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wide ${
                    recorder.recording ? "text-rose-300" : "text-amber-300"
                  }`}
                >
                  {recorder.recording ? (
                    <>
                      <MicPulse tone="rose" /> Speaking
                    </>
                  ) : (
                    "Processing your voice"
                  )}
                </div>
                <BouncingDots />
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {alerts.length > 0 && (
          <div className="border-t border-rose-500/30 bg-rose-950/40 px-4 py-2 text-xs text-rose-200">
            {alerts.map((a) => (
              <p key={a}>{a}</p>
            ))}
          </div>
        )}

        {!completed && (
          <div className="border-t border-[#3c4043] bg-[#202124] p-4">
            <VoiceAnswerPanel
              answer={answer}
              setAnswer={setAnswer}
              sending={sending}
              simulating={simulating}
              aiSpeaking={aiSpeaking}
              started={started}
              voiceArmed={voiceArmed}
              speaking={Boolean(livePartial) || recorder.recording}
              voiceError={voiceError}
              onStart={() => void handleStart()}
              onArmVoice={() => setVoiceArmed(true)}
              onPauseVoice={() => setVoiceArmed(false)}
              conversation={conversation}
              recorder={recorder}
              onSubmitTyped={() => void submitSpeech(answer)}
              onAuto={() => void runAutoInterview()}
            />
          </div>
        )}
      </aside>
    </div>
  );
}

function VoiceAnswerPanel({
  answer,
  setAnswer,
  sending,
  simulating,
  aiSpeaking,
  started,
  voiceArmed,
  speaking,
  voiceError,
  onStart,
  onArmVoice,
  onPauseVoice,
  conversation,
  recorder,
  onSubmitTyped,
  onAuto,
}: {
  answer: string;
  setAnswer: (v: string) => void;
  sending: boolean;
  simulating: boolean;
  aiSpeaking: boolean;
  started: boolean;
  voiceArmed: boolean;
  speaking: boolean;
  voiceError: string | null;
  onStart: () => void;
  onArmVoice: () => void;
  onPauseVoice: () => void;
  conversation: ReturnType<typeof useConversationSpeech>;
  recorder: ReturnType<typeof useRecorderTranscribe>;
  onSubmitTyped: () => void;
  onAuto: () => void;
}) {
  const micDenied = conversation.denied;
  const statusText = recorder.transcribing
    ? "Transcribing your answer…"
    : speaking
      ? "I can hear you — keep talking, then pause when done"
      : aiSpeaking
        ? `${RECRUITER_NAME} is asking…`
        : sending
          ? "Sending your answer…"
          : recorder.listening || conversation.listening
            ? "Listening — just start speaking"
            : micDenied
              ? "Mic blocked — allow it in your browser, or type below"
              : voiceArmed
                ? "Mic paused"
                : "Ready when you are";

  return (
    <div className="space-y-3">
      <div className="rounded-xl border border-[#5f6368] bg-[#3c4043]/60 px-4 py-3">
        <div className="flex items-center gap-2">
          {speaking ? (
            <MicPulse tone="rose" />
          ) : recorder.transcribing ? (
            <BouncingDots />
          ) : recorder.listening || conversation.listening ? (
            <IconMic className="h-4 w-4 shrink-0 text-[#8ab4f8]" />
          ) : (
            <IconMicOff className="h-4 w-4 shrink-0 text-[#9aa0a6]" />
          )}
          <p className="text-sm text-[#e8eaed]">{statusText}</p>
        </div>
        <p className="mt-2 text-xs text-[#9aa0a6]">
          {!started
            ? `Press “Start interview” to meet ${RECRUITER_NAME} and answer out loud.`
            : voiceError
              ? voiceError
              : micDenied
                ? "Microphone permission is blocked. Allow it in your browser to answer by voice."
                : "Just answer out loud after each question — your voice is transcribed into the chat automatically."}
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {!started && (
          <button
            type="button"
            disabled={simulating}
            onClick={onStart}
            className="inline-flex items-center gap-2 rounded-full bg-[#8ab4f8] px-5 py-2 text-xs font-semibold text-[#202124]"
          >
            <IconMic className="h-4 w-4" />
            Start interview
          </button>
        )}
        {started && !micDenied && (
          <button
            type="button"
            disabled={simulating || aiSpeaking}
            onClick={voiceArmed ? onPauseVoice : onArmVoice}
            className={`inline-flex items-center gap-2 rounded-full px-4 py-2 text-xs font-semibold ${
              voiceArmed
                ? "bg-[#5f6368] text-white hover:bg-[#70757a]"
                : "bg-[#8ab4f8] text-[#202124] hover:bg-[#a7c7fb]"
            }`}
          >
            {voiceArmed ? <IconMicOff className="h-4 w-4" /> : <IconMic className="h-4 w-4" />}
            {voiceArmed ? "Pause mic" : "Resume mic"}
          </button>
        )}
        {started && (
          <button
            type="button"
            disabled={simulating}
            onClick={onAuto}
            className="rounded-full px-4 py-2 text-xs text-[#9aa0a6] hover:text-white"
          >
            Auto demo
          </button>
        )}
      </div>

      {/* Type box only appears if voice can't work, so there's no dead-end. */}
      {started && (micDenied || Boolean(voiceError)) && (
        <div className="space-y-2 border-t border-[#3c4043] pt-3">
          <textarea
            value={answer}
            onChange={(e) => setAnswer(e.target.value)}
            rows={3}
            disabled={simulating || sending || aiSpeaking}
            placeholder="Voice unavailable — type your answer here"
            className="input w-full resize-none !border-[#5f6368] !bg-[#3c4043] !text-white placeholder:text-[#9aa0a6]"
          />
          <button
            type="button"
            disabled={sending || simulating || aiSpeaking || !answer.trim()}
            onClick={onSubmitTyped}
            className="rounded-full bg-[#8ab4f8] px-5 py-2 text-xs font-semibold text-[#202124] disabled:opacity-40"
          >
            {sending ? "Sending…" : "Submit answer"}
          </button>
        </div>
      )}
    </div>
  );
}

function MicPulse({ tone = "blue" }: { tone?: "blue" | "rose" }) {
  const ring = tone === "rose" ? "bg-rose-400" : "bg-[#8ab4f8]";
  const text = tone === "rose" ? "text-rose-400" : "text-[#8ab4f8]";
  return (
    <span className="relative inline-flex h-4 w-4 shrink-0 items-center justify-center">
      <span
        className={`absolute inline-flex h-full w-full animate-ping rounded-full opacity-60 ${ring}`}
      />
      <IconMic className={`relative h-4 w-4 ${text}`} />
    </span>
  );
}

function BouncingDots({ tone = "blue" }: { tone?: "blue" | "rose" }) {
  const color = tone === "rose" ? "#f87171" : "#9bb8f0";
  return (
    <span className="inline-flex items-center gap-1 py-1" aria-label="processing">
      {[0, 1, 2].map((i) => (
        <span
          key={i}
          className="h-1.5 w-1.5 animate-bounce rounded-full"
          style={{ backgroundColor: color, animationDelay: `${i * 0.15}s` }}
        />
      ))}
    </span>
  );
}

function TranscriptBubble({ message }: { message: Message }) {
  const isCandidate = message.role === "candidate";
  const source = message.source ?? "chat";
  return (
    <div className={`flex ${isCandidate ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[90%] rounded-2xl px-3 py-2 text-sm ${
          isCandidate
            ? "bg-[#8ab4f8] text-[#202124]"
            : "border border-[#5f6368] bg-[#3c4043] text-[#e8eaed]"
        }`}
      >
        <div className="mb-1 flex flex-wrap items-center gap-1 text-[10px] uppercase tracking-wide opacity-70">
          <span>{isCandidate ? "You" : `${RECRUITER_NAME} · Recruiter`}</span>
          {source === "speech" && <span>· voice</span>}
          {message.criterion && <span>· {message.criterion}</span>}
        </div>
        {message.content}
      </div>
    </div>
  );
}
