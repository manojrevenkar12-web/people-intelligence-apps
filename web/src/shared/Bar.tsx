import { motion, useReducedMotion } from "framer-motion";
import styles from "./Bar.module.css";

interface Props { value: number; max: number; tone: "before" | "after" | "ai"; label: string; delay?: number }

/** A thin horizontal bar anchored left. Grows once on first render; static when reduced motion is on. */
export function Bar({ value, max, tone, label, delay = 0 }: Props) {
  const reduce = useReducedMotion();
  const width = max > 0 ? Math.max(0.004, value / max) : 0;
  return (
    <div className={styles.track} role="img" aria-label={label}>
      <motion.div
        className={`${styles.fill} ${styles[tone]}`}
        initial={reduce ? false : { scaleX: 0 }}
        animate={{ scaleX: 1 }}
        transition={{ duration: 0.5, delay, ease: [0.2, 0, 0, 1] }}
        style={{ width: `${width * 100}%` }}
      />
    </div>
  );
}
