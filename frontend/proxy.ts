import { NextRequest, NextResponse } from "next/server";

const SESSION_COOKIE = "chessanalyst_session";
const PROTECTED_PREFIXES = ["/games", "/dashboard"];

export function proxy(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const isProtected = PROTECTED_PREFIXES.some((p) => pathname.startsWith(p));
  if (isProtected && !request.cookies.has(SESSION_COOKIE)) {
    const login = new URL("/login", request.url);
    login.searchParams.set("next", pathname);
    return NextResponse.redirect(login);
  }
  return NextResponse.next();
}

export const config = {
  matcher: ["/games/:path*", "/dashboard/:path*"],
};
