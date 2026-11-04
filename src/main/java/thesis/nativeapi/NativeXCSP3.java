package thesis.nativeapi;

import org.graalvm.nativeimage.IsolateThread;
import org.graalvm.nativeimage.c.function.CEntryPoint;
import org.graalvm.nativeimage.c.type.CCharPointer;
import org.graalvm.nativeimage.c.type.CTypeConversion;

import org.maxicp.modeling.xcsp3.XCSP3;
import org.maxicp.search.blackbox.ModelingBlackBox;
import org.maxicp.search.blackbox.SearchStatus;

import org.graalvm.nativeimage.c.type.CIntPointer;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicLong;

public final class NativeXCSP3 {

    private NativeXCSP3() {
    }

    private static final ConcurrentHashMap<Long, String> RESULTS =
            new ConcurrentHashMap<>();

    private static final AtomicLong NEXT_RESULT_ID =
            new AtomicLong(1);

    @CEntryPoint(name = "maxicp_xcsp3_solve")
    public static int solve(
            IsolateThread thread,
            CCharPointer filename,
            int timeLimitSeconds
    ) {
        try {
            String path = CTypeConversion.toJavaString(filename);

            if (path == null || path.isBlank()) {
                return -2;
            }

            int timeout = timeLimitSeconds > 0
                    ? timeLimitSeconds
                    : Integer.MAX_VALUE;

            try (XCSP3.XCSP3LoadedInstance instance = XCSP3.load(path)) {

                ModelingBlackBox.Result result;

                if (instance.objective() == null) {
                    result = ModelingBlackBox.solve(
                            instance.md(),
                            instance.decisionVars(),
                            timeout
                    );
                } else {
                    result = ModelingBlackBox.optimize(
                            instance.md(),
                            instance.decisionVars(),
                            instance.objective(),
                            timeout
                    );
                }

                SearchStatus status = result.status();
                boolean hasSolution = result.solution().isPresent();

                if (status == SearchStatus.UNSAT) {
                    return 0;
                }

                if (status == SearchStatus.PROVEN_OPTIMAL) {
                    return 2;
                }

                if (hasSolution) {
                    return 1;
                }

                return -1;
            }

        } catch (Throwable t) {
            t.printStackTrace();
            return -2;
        }
    }

    @CEntryPoint(name = "maxicp_xcsp3_solve_result")
    public static long solveResult(
            IsolateThread thread,
            CCharPointer filename,
            int timeLimitSeconds
    ) {
        try {
            if (filename.isNull()) {
                return -1;
            }

            String path = CTypeConversion.toJavaString(filename);

            if (path.isBlank()) {
                return -1;
            }

            String json = NativeXCSP3Result.solve(path, timeLimitSeconds);

            long id = NEXT_RESULT_ID.getAndIncrement();
            RESULTS.put(id, json);

            return id;

        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }

    @CEntryPoint(name = "maxicp_xcsp3_result_json")
    public static int resultJson(
            IsolateThread thread,
            long resultId,
            CCharPointer buffer,
            int bufferSize
    ) {
        try {
            String json = RESULTS.get(resultId);

            if (json == null) {
                return -1;
            }

            byte[] bytes = json.getBytes(StandardCharsets.UTF_8);
            int required = bytes.length + 1;

            if (bufferSize == 0) {
                return required;
            }

            if (bufferSize < required || buffer.isNull()) {
                return -2;
            }

            for (int i = 0; i < bytes.length; i++) {
                buffer.write(i, bytes[i]);
            }

            buffer.write(bytes.length, (byte) 0);

            return required;

        } catch (Throwable t) {
            t.printStackTrace();
            return -3;
        }
    }

    @CEntryPoint(name = "maxicp_xcsp3_result_destroy")
    public static int resultDestroy(
            IsolateThread thread,
            long resultId
    ) {
        try {
            return RESULTS.remove(resultId) != null ? 0 : -1;
        } catch (Throwable t) {
            t.printStackTrace();
            return -1;
        }
    }
}