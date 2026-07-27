"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { useAuthStore } from "@/lib/auth-store";

export default function Home() {
  const router = useRouter();
  const { user, isBootstrapping } = useAuthStore();

  useEffect(() => {
    if (isBootstrapping) return;
    router.replace(user ? "/dashboard" : "/login");
  }, [isBootstrapping, user, router]);

  return null;
}
