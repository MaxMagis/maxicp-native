package thesis.nativeapi;

import org.maxicp.modeling.xcsp3.XCSP3;

public class CompareJVM {
    public static void main(String[] args) throws Exception {
        XCSP3.runWithBlackBox(args[0], 10);
    }
}