import React, { useEffect, useRef } from "react";
import type { BuildingData } from "../types/campus";

interface Indoor3DModalProps {
  open: boolean;
  buildingId: string;
  initialFromId?: string;
  initialRoomId?: string;
  initialMode?: "auto" | "stairs" | "lift";
  buildings: BuildingData[];
  onClose: () => void;
}

export const Indoor3DModal: React.FC<Indoor3DModalProps> = ({
  open,
  buildingId,
  initialFromId,
  initialRoomId,
  initialMode = "auto",
  buildings,
  onClose,
}) => {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const indoorRef = useRef<any>(null);
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;

  useEffect(() => {
    const host = hostRef.current;
    const legacy = window.__LEGACY_3D__;
    if (!host || !legacy || buildings.length === 0) return;

    // Ensure global BUILDINGS matches backend list before IndoorView builds selector
    const bArr: [string, number, number, number, number, number][] = buildings.map((b) => [
      b.id,
      b.x_px,
      b.y_px,
      b.width_px,
      b.height_px,
      b.floors,
    ]);
    const gBuildings = (window as any).BUILDINGS;
    if (Array.isArray(gBuildings)) {
      gBuildings.splice(0, gBuildings.length, ...bArr);
    }

    host.innerHTML = "";
    const instance = new legacy.IndoorView(host, {
      onClose: () => {
        onCloseRef.current();
      },
    });
    indoorRef.current = instance;

    return () => {
      try {
        instance.close();
        instance.renderer?.forceContextLoss?.();
        instance.renderer?.dispose?.();
      } catch {
        // ignore
      }
      indoorRef.current = null;
      host.innerHTML = "";
    };
  }, [buildings]);

  useEffect(() => {
    const inst = indoorRef.current;
    if (!inst) return;
    if (open) {
      inst.open(buildingId, initialRoomId || null, initialMode || "auto", initialFromId || null);
    } else if (inst.isOpen) {
      inst.close();
    }
  }, [open, buildingId, initialFromId, initialRoomId, initialMode]);

  return (
    <div
      className={`fixed inset-0 z-50 ${open ? "block" : "hidden"}`}
      aria-hidden={!open}
    >
      <div ref={hostRef} className="relative w-full h-full" />
    </div>
  );
};
