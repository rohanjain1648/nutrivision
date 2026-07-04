import { useRef } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { Float, OrbitControls } from "@react-three/drei";
import * as THREE from "three";
import type { Totals } from "../types";

// A tasteful 3D accent: three orbiting macro rings (protein / carbs / fat)
// sized by their share of the day's intake, around a pulsing calorie core.

const COLORS = {
  protein: "#34d399", // emerald
  carbs: "#38bdf8", // sky
  fat: "#fbbf24", // amber
  core: "#a7f3d0",
};

function Ring({
  radius,
  color,
  speed,
  tilt,
  thickness,
}: {
  radius: number;
  color: string;
  speed: number;
  tilt: [number, number, number];
  thickness: number;
}) {
  const ref = useRef<THREE.Mesh>(null);
  useFrame((_, delta) => {
    if (ref.current) ref.current.rotation.z += delta * speed;
  });
  return (
    <mesh ref={ref} rotation={tilt}>
      <torusGeometry args={[radius, thickness, 24, 96]} />
      <meshStandardMaterial
        color={color}
        emissive={color}
        emissiveIntensity={0.55}
        roughness={0.35}
        metalness={0.3}
      />
    </mesh>
  );
}

function Core() {
  const ref = useRef<THREE.Mesh>(null);
  useFrame((state) => {
    if (ref.current) {
      const s = 1 + Math.sin(state.clock.elapsedTime * 2) * 0.06;
      ref.current.scale.setScalar(s);
    }
  });
  return (
    <mesh ref={ref}>
      <icosahedronGeometry args={[0.75, 2]} />
      <meshStandardMaterial
        color={COLORS.core}
        emissive={COLORS.core}
        emissiveIntensity={0.6}
        roughness={0.2}
        metalness={0.1}
      />
    </mesh>
  );
}

export default function MacroOrb({ totals }: { totals: Totals }) {
  const macroSum = Math.max(1, totals.protein_g + totals.carbs_g + totals.fat_g);
  // Ring thickness scales with each macro's share (min so empty state still renders).
  const t = (g: number) => 0.04 + (g / macroSum) * 0.28;

  return (
    <Canvas camera={{ position: [0, 0, 6], fov: 45 }} dpr={[1, 2]}>
      <ambientLight intensity={0.6} />
      <pointLight position={[5, 5, 5]} intensity={1.2} />
      <pointLight position={[-5, -3, 2]} intensity={0.5} color="#38bdf8" />

      <Float speed={1.4} rotationIntensity={0.4} floatIntensity={0.6}>
        <Core />
        <Ring radius={1.6} color={COLORS.protein} speed={0.4} tilt={[1.2, 0.3, 0]} thickness={t(totals.protein_g)} />
        <Ring radius={2.2} color={COLORS.carbs} speed={-0.3} tilt={[0.5, 1.1, 0.2]} thickness={t(totals.carbs_g)} />
        <Ring radius={2.8} color={COLORS.fat} speed={0.25} tilt={[1.6, 0.8, 0.4]} thickness={t(totals.fat_g)} />
      </Float>

      <OrbitControls enableZoom={false} enablePan={false} autoRotate autoRotateSpeed={0.6} />
    </Canvas>
  );
}
