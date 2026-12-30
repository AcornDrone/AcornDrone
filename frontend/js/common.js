// 지정한 HTTP 메서드로 API 호출 및 JSON 응답 처리
async function requestApi(path, method, { body, headers } = {}) {
  if (typeof method !== "string" || !method.trim()) {
    throw new TypeError("HTTP 메서드를 지정해 주세요.");
  }

  const requestMethod = method.trim().toUpperCase();
  const requestHeaders = new Headers(headers);
  if (!requestHeaders.has("Accept")) {
    requestHeaders.set("Accept", "application/json");
  }

  const token = sessionStorage.getItem("access_token");
  if (token && !requestHeaders.has("Authorization")) {
    requestHeaders.set("Authorization", `Bearer ${token}`);}

  const options = { method: requestMethod, headers: requestHeaders };
  if (body !== undefined) {
    if (requestMethod === "GET" || requestMethod === "HEAD") {
      throw new TypeError("GET과 HEAD 요청의 입력값은 URL 쿼리에 넣어 주세요.");
    }
    if (!requestHeaders.has("Content-Type")) {
      requestHeaders.set("Content-Type", "application/json");
    }
    options.body = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error("서버에 연결할 수 없습니다. 잠시 후 다시 시도해 주세요.");
  }

  if (response.status === 422) {
    throw new Error("입력값을 확인해 주세요.");
  }
  if (!response.ok) {
    // 오류 응답의 JSON 파싱 실패 시 기본 메시지 사용
    const error = await response.json().catch(() => null);
    const detail = typeof error?.detail === "string" ? error.detail : "";
    throw new Error(error?.message || detail || "요청을 처리할 수 없습니다. 잠시 후 다시 시도해 주세요.");
  }
  if (requestMethod === "HEAD" || response.status === 204 || response.status === 205) {
    return null;
  }

  try {
    return await response.json();
  } catch {
    throw new Error("서버 응답을 읽을 수 없습니다. 잠시 후 다시 시도해 주세요.");
  }
}
