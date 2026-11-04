package thesis.nativeapi;

import org.maxicp.modeling.xcsp3.XCSP3;
import org.maxicp.search.blackbox.ModelingBlackBox;
import org.maxicp.search.blackbox.SearchStatus;
import org.maxicp.util.exception.InconsistencyException;

import java.util.List;

public final class NativeXCSP3Result {

    private NativeXCSP3Result() {
    }

    public static String solve(String filename, int timeLimitSeconds) throws Exception {
        int timeout = timeLimitSeconds > 0
                ? timeLimitSeconds
                : Integer.MAX_VALUE;

        try (XCSP3.XCSP3LoadedInstance instance = XCSP3.load(filename)) {

            boolean optimization = instance.objective() != null;

            ModelingBlackBox.Result result;

            try {
                result = optimization
                        ? ModelingBlackBox.optimize(
                                instance.md(),
                                instance.decisionVars(),
                                instance.objective(),
                                timeout)
                        : ModelingBlackBox.solve(
                                instance.md(),
                                instance.decisionVars(),
                                timeout);
            } catch (InconsistencyException e) {
                return "{\"status\":\"UNSAT\","
                        + "\"raw_status\":\"UNSAT\","
                        + "\"solution\":null,"
                        + "\"objective\":null}";
            }

            String status = statusName(
                    result.status(),
                    result.solution().isPresent(),
                    optimization
            );

            String[] ids = instance.decisionVarIds();
            List<Integer> values = result.solution().orElse(List.of());

            if (result.solution().isPresent() && ids.length != values.size()) {
                throw new IllegalStateException("Variable/value count mismatch");
            }

            StringBuilder json = new StringBuilder();
            json.append("{\"status\":\"").append(status).append("\"");
            json.append(",\"raw_status\":\"").append(result.status().name()).append("\"");
            json.append(",\"solution\":");

            if (result.solution().isEmpty()) {
                json.append("null");
            } else {
                json.append("{");
                for (int i = 0; i < ids.length; i++) {
                    if (i > 0) json.append(",");
                    json.append("\"").append(escape(ids[i])).append("\":");
                    json.append(values.get(i));
                }
                json.append("}");
            }

            json.append(",\"objective\":");
            if (result.objectiveValue().isPresent()) {
                json.append(result.objectiveValue().get());
            } else {
                json.append("null");
            }

            json.append("}");
            return json.toString();
        }
    }

    private static String statusName(
            SearchStatus status,
            boolean hasSolution,
            boolean optimization
    ) {
        if (optimization && status == SearchStatus.PROVEN_OPTIMAL) {
            return "OPTIMAL";
        }
        if (status == SearchStatus.UNSAT) {
            return "UNSAT";
        }
        if (hasSolution) {
            return "SAT";
        }
        return "UNKNOWN";
    }

    private static String escape(String value) {
        return value.replace("\\", "\\\\")
                .replace("\"", "\\\"")
                .replace("\n", "\\n")
                .replace("\r", "\\r")
                .replace("\t", "\\t");
    }
}