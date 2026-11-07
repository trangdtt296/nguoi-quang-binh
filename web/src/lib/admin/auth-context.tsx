"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ACCESS_KEY,
  SESSION_ENDED_EVENT,
  fetchCurrentUser,
  hasStoredSession,
  login as apiLogin,
  logout as apiLogout,
  type AdminUser,
} from "./api-client";

interface AuthState {
  user: AdminUser | null;
  /** Đang kiểm tra token lúc mới tải trang. */
  loading: boolean;
  signIn: (email: string, password: string) => Promise<void>;
  signOut: () => void;
  /**
   * Kết thúc phiên trong bộ nhớ khi token đã mất (tab khác đăng xuất, token bị
   * thu hồi). Không gọi API; AdminShell thấy user = null sẽ đưa về trang đăng nhập.
   */
  endSession: () => void;
  /** Vai trò có đủ quyền xuất bản và xóa không. */
  isAdmin: boolean;
  isSuperAdmin: boolean;
}

const AuthContext = createContext<AuthState | null>(null);

const CURRENT_USER_KEY = ["auth", "me"] as const;

export function AuthProvider({ children }: { children: ReactNode }) {
  const router = useRouter();
  const queryClient = useQueryClient();

  // Lúc mới tải trang, hỏi lại server xem token còn hiệu lực không — thay vì
  // tin vào token đã lưu, vì tài khoản có thể đã bị khóa trong lúc đó.
  const { data: user = null, isPending } = useQuery({
    queryKey: CURRENT_USER_KEY,
    queryFn: fetchCurrentUser,
    staleTime: Infinity,
    retry: false,
  });

  const signIn = useCallback(
    async (email: string, password: string) => {
      const signedIn = await apiLogin(email, password);
      queryClient.setQueryData(CURRENT_USER_KEY, signedIn);
    },
    [queryClient],
  );

  const endSession = useCallback(() => {
    // Đặt user = null TRƯỚC rồi mới xóa phần cache còn lại. Làm ngược lại
    // (clear() trước) thì component đang theo dõi vẫn giữ bản user cũ, nên bấm
    // Back sau khi đăng xuất vẫn thấy màn hình quản trị.
    queryClient.setQueryData(CURRENT_USER_KEY, null);
    // Xóa dữ liệu đã tải để người đăng nhập sau không thấy dữ liệu của người trước.
    queryClient.removeQueries({ predicate: (query) => query.queryKey[0] !== CURRENT_USER_KEY[0] });
  }, [queryClient]);

  const signOut = useCallback(() => {
    apiLogout();
    endSession();
    // replace: Back không quay lại được trang quản trị vừa rời.
    router.replace("/admin/login");
  }, [endSession, router]);

  // Tab khác đăng xuất (xóa token trong localStorage) hoặc API báo phiên đã
  // hết: kết thúc phiên ở tab này ngay, không đợi người dùng thao tác.
  useEffect(() => {
    const onStorage = (event: StorageEvent) => {
      if ((event.key === ACCESS_KEY || event.key === null) && !hasStoredSession()) endSession();
    };
    window.addEventListener("storage", onStorage);
    window.addEventListener(SESSION_ENDED_EVENT, endSession);
    return () => {
      window.removeEventListener("storage", onStorage);
      window.removeEventListener(SESSION_ENDED_EVENT, endSession);
    };
  }, [endSession]);

  const value = useMemo<AuthState>(
    () => ({
      user,
      loading: isPending,
      signIn,
      signOut,
      endSession,
      isAdmin: user?.role === "admin" || user?.role === "super_admin",
      isSuperAdmin: user?.role === "super_admin",
    }),
    [user, isPending, signIn, signOut, endSession],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth phải được dùng bên trong AuthProvider");
  }
  return context;
}
