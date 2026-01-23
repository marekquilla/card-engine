// src/hooks/useGameView.js
import { useMemo, useState, useEffect } from "react";

function normalizeGameName(raw = "") {
    // remove diacritics, spaces and lower-case
    // using Unicode normalization to strip diacritics
    const noDiacritics = raw
        .normalize("NFD")
        .replace(/\p{Diacritic}/gu, "")
        .toLowerCase()
        .replace(/\s+/g, "");
    return noDiacritics;
}

export default function useGameView(gameState) {
    // === PLAYERS =====================================================
    const players = useMemo(() => {
        if (!gameState) return [];
        return gameState.players || [];
    }, [gameState]);

    // === CURRENT PLAYER (ENGINE) ====================================
    // backend.current_player may be a number (index) or a string (name or numeric-string)
    const currentPlayerName = useMemo(() => {
        if (!gameState) return null;
        const cp = gameState.current_player;
        if (typeof cp === "number") {
            return players[cp] ?? null;
        }
        if (typeof cp === "string" && /^\d+$/.test(cp)) {
            // numeric-string -> interpret as index
            return players[parseInt(cp, 10)] ?? null;
        }
        return cp || null;
    }, [gameState, players]);

    // === VIEWER ======================================================
    const [viewPlayerIndex, setViewPlayerIndex] = useState(0);

    // when players change or current player changes, try to keep viewer sensible
    useEffect(() => {
        // if current player is a known player, show them; else reset to 0
        if (players.length === 0) {
            setViewPlayerIndex(0);
            return;
        }
        const idx = players.indexOf(currentPlayerName);
        setViewPlayerIndex(idx >= 0 ? idx : 0);
    }, [players, currentPlayerName]);

    const viewPlayerName = players[viewPlayerIndex] ?? null;

    const nextViewer = () => {
        if (!players.length) return;
        setViewPlayerIndex((i) => (i + 1) % players.length);
    };

    const prevViewer = () => {
        if (!players.length) return;
        setViewPlayerIndex((i) => (i - 1 + players.length) % players.length);
    };

    // === HAND OF VIEWED PLAYER ======================================
    const viewHand = useMemo(() => {
        if (!gameState || !viewPlayerName) return [];
        return gameState.hands?.[viewPlayerName] || [];
    }, [gameState, viewPlayerName]);

    // === TURN INFO ===================================================
    const isViewPlayersTurn = !!viewPlayerName && viewPlayerName === currentPlayerName;

    // === GAME TYPE FLAGS ============================================
    const gameRaw = gameState?.game || "";
    const g = normalizeGameName(gameRaw);

    // tolerate many spellings: "prsi" / "prší" -> "prsi"
    const isPrsi = g.includes("prsi") || g.includes("prsi"); // covers prsi / prší
    const isZoliky = g.includes("zoliky") || g.includes("zoliky") || g.includes("zoliky"); // just normalized
    const isWar = g.includes("valka") || g.includes("war") || g.includes("valka"); // válka / war
    const isBlackjack = g.includes("blackjack") || g.includes("blackjack");
    const isPoker = g.includes("poker") || g.includes("poker");

    return {
        // players
        players,

        // engine turn
        currentPlayerName,

        // viewer
        viewPlayerName,
        viewHand,
        isViewPlayersTurn,
        nextViewer,
        prevViewer,

        // game flags
        isWar,
        isBlackjack,
        isPoker,
        isPrsi,
        isZoliky,
    };
}
