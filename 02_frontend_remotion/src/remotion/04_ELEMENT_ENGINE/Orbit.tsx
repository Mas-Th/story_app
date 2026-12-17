import { ThreeCanvas } from "@remotion/three";
import { format } from "../01_VIDEO_CONFIG";

export const Orbit = ({ t }: { t: number }) => (
  <ThreeCanvas
    width={format.width}
    height={format.height}
    camera={{ position: [0, 0, 5], fov: 43 }}
  >
    <ambientLight intensity={0.5} />
    <directionalLight position={[3, 4, 4]} intensity={3} color="#fff0cd" />
    <pointLight position={[1, -2, 2]} intensity={27} color="#5bdadf" />
    <group position={[1.28, 0.22, 0]} rotation={[0.5 + t, t * 2, 0.2 + t]}>
      <mesh>
        <torusKnotGeometry args={[0.86, 0.225, 168, 24, 2, 3]} />
        <meshStandardMaterial
          color="#ed9859"
          metalness={0.36}
          roughness={0.29}
        />
      </mesh>
      <mesh rotation={[1, 0, 0]}>
        <torusGeometry args={[1.58, 0.009, 8, 120]} />
        <meshBasicMaterial color="#8ce3ef" />
      </mesh>
    </group>
  </ThreeCanvas>
);
