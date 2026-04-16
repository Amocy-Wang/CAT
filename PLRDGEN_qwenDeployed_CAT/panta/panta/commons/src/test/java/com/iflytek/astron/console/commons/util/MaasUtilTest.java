package com.iflytek.astron.console.commons.util;

import cn.hutool.core.collection.ListUtil;
import cn.hutool.core.util.ObjectUtil;
import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONObject;
import com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper;
import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import com.iflytek.astron.console.commons.constant.ResponseEnum;
import com.iflytek.astron.console.commons.dto.bot.*;
import com.iflytek.astron.console.commons.dto.workflow.MaasApi;
import com.iflytek.astron.console.commons.entity.bot.ChatBotBase;
import com.iflytek.astron.console.commons.entity.bot.ChatBotTag;
import com.iflytek.astron.console.commons.entity.bot.UserLangChainInfo;
import com.iflytek.astron.console.commons.enums.bot.BotUploadEnum;
import com.iflytek.astron.console.commons.exception.BusinessException;
import com.iflytek.astron.console.commons.mapper.bot.ChatBotBaseMapper;
import com.iflytek.astron.console.commons.service.bot.ChatBotTagService;
import com.iflytek.astron.console.commons.service.data.UserLangChainDataService;
import com.iflytek.astron.console.commons.service.workflow.impl.WorkflowBotParamServiceImpl;
import com.iflytek.astron.console.commons.util.space.SpaceInfoUtil;
import jakarta.annotation.Resource;
import jakarta.servlet.http.Cookie;
import jakarta.servlet.http.HttpServletRequest;
import lombok.extern.slf4j.Slf4j;
import okhttp3.*;
import org.apache.commons.lang3.StringUtils;
import org.redisson.api.RedissonClient;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.io.IOException;
import java.time.Duration;
import java.util.*;
import java.util.stream.Collectors;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
import static org.junit.jupiter.api.Assertions.*;
import org.junit.jupiter.api.Test;
import static org.mockito.Mockito.mock; import static org.mockito.Mockito.*;
import static org.junit.jupiter.api.Assertions.*;
import org.junit.jupiter.api.Test;
import static org.mockito.Mockito.*;
import static org.junit.jupiter.api.Assertions.*;
import org.junit.jupiter.api.Test;
import com.iflytek.astron.console.commons.enums.bot.BotUploadEnum;
import static org.junit.jupiter.api.Assertions.*;
import org.junit.jupiter.api.Test;
import okhttp3.*;
import static org.mockito.Mockito.*;
import static org.junit.jupiter.api.Assertions.*;
import org.junit.jupiter.api.Test;
import okhttp3.*;
import com.alibaba.fastjson2.JSONObject;
import static org.junit.jupiter.api.Assertions.*;
import org.junit.jupiter.api.Test;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONArray;
import static org.junit.jupiter.api.Assertions.*;
import org.junit.jupiter.api.Test;
import com.iflytek.astron.console.commons.exception.BusinessException;

public class MaasUtilTest {


    @Test
    public void testDeleteSynchronizeWithNullParameters_8296883() {
        JSONObject result = maasUtil.deleteSynchronize(null, null, null);
        assertNotNull(result);
        assertTrue(result.isEmpty());
    }


    @Test
    public void testDeleteSynchronizeWithInvalidVersion_2421274() {
        ChatBotBase base = new ChatBotBase();
        base.setVersion(2); // Invalid version
        
        when(chatBotBaseMapper.selectById(anyInt())).thenReturn(base);
        
        JSONObject result = maasUtil.deleteSynchronize(1, 1L, mockRequest);
        assertNotNull(result);
        assertTrue(result.isEmpty());
    }


    @Test
    public void testSynchronizeWorkFlowWithNullUserLangChainInfo_6138752() {
        UserLangChainInfo userLangChainInfo = null;
        BotCreateForm botCreateForm = new BotCreateForm();
        botCreateForm.setBotId(1);
        botCreateForm.setName("test");
        botCreateForm.setAvatar("avatar");
        botCreateForm.setBotDesc("desc");
        botCreateForm.setPrologue("prologue");
        botCreateForm.setInputExample("example");
        botCreateForm.setAppBackground("background");
        botCreateForm.setBotType(0);
        
        when(mockRequest.getHeader("Authorization")).thenReturn("Bearer token");
        
        JSONObject result = maasUtil.synchronizeWorkFlow(userLangChainInfo, botCreateForm, mockRequest, 1L, 3, null);
        assertNotNull(result);
    }


    @Test
    public void testGetAuthorizationHeaderWithEmptyHeader_2295623() {
        when(mockRequest.getHeader("Authorization")).thenReturn("");
        String result = MaasUtil.getAuthorizationHeader(mockRequest);
        assertEquals("", result);
    }


    @Test
    public void testGetFileTypeWithValidArrayParameter_9224245() {
        JSONObject param = new JSONObject();
        param.put("fileType", "array");
        
        int result = MaasUtil.getFileType("pdf", param);
        assertEquals(BotUploadEnum.DOC_ARRAY.getValue(), result);
    }


    @Test
    public void testSetBotTagWithNullRedisData_9028185() {
        JSONObject botInfo = new JSONObject();
        botInfo.put("botId", 1);
        
        when(redissonClient.getBucket(MaasUtil.BOT_TAG_LIST)).thenReturn(mockBucket);
        when(mockBucket.get()).thenReturn(null);
        
        assertDoesNotThrow(() -> maasUtil.setBotTag(botInfo));
    }


    @Test
    public void testCreateApiInternalWithSuccessfulResponses_4878824() {
        String flowId = "flow123";
        String appid = "app456";
        
        when(mockHttpClient.newCall(any(Request.class))).thenAnswer(invocation -> {
            Request request = invocation.getArgument(0);
            Response response = new Response.Builder()
                .request(request)
                .protocol(Protocol.HTTP_1_1)
                .code(200)
                .message("OK")
                .body(ResponseBody.create("{\"code\": 0}", MediaType.parse("application/json")))
                .build();
            return new MockResponse().setResponseCode(200);
        });
        
        JSONObject result = maasUtil.createApiInternal(flowId, appid, null, null);
        assertNotNull(result);
    }


    @Test
    public void testCopyWorkFlowWithSuccessfulResponse_666830() {
        Long maasId = 123L;
        Integer version = 1;
        Long targetId = 456L;
        TalkAgentConfigDto talkAgentConfig = new TalkAgentConfigDto();
        
        when(mockHttpClient.newCall(any(Request.class))).thenAnswer(invocation -> {
            Request request = invocation.getArgument(0);
            Response response = new Response.Builder()
                .request(request)
                .protocol(Protocol.HTTP_1_1)
                .code(200)
                .message("OK")
                .body(ResponseBody.create("{\"code\": 0}", MediaType.parse("application/json")))
                .build();
            return new MockResponse().setResponseCode(200);
        });
        
        JSONObject result = maasUtil.copyWorkFlow(maasId, mockRequest, version, targetId, talkAgentConfig);
        assertNotNull(result);
    }


    @Test
    public void testGetInputsTypeWithEmptyResponseBody_9781741() {
        UserLangChainInfo chainInfo = new UserLangChainInfo();
        chainInfo.setFlowId("flow123");
        
        when(mockHttpClient.newCall(any(Request.class))).thenAnswer(invocation -> {
            Request request = invocation.getArgument(0);
            Response response = new Response.Builder()
                .request(request)
                .protocol(Protocol.HTTP_1_1)
                .code(200)
                .message("OK")
                .body(null)
                .build();
            return new MockResponse().setResponseCode(200);
        });
        
        JSONObject result = maasUtil.getInputsType(1, chainInfo, "Bearer token");
        assertNull(result);
    }


    @Test
    public void testKeepOldValueWithEmptyList_6277035() {
        List<JSONObject> extraInputs = new ArrayList<>();
        
        JSONObject result = MaasUtil.keepOldValue(extraInputs);
        assertNotNull(result);
        assertTrue(result.isEmpty());
    }


    @Test
    public void testDeleteSynchronizeWithValidParameters_4727515() {
        ChatBotBase base = new ChatBotBase();
        base.setVersion(3);
        
        UserLangChainInfo info = new UserLangChainInfo();
        info.setMaasId(123L);
        
        when(chatBotBaseMapper.selectById(anyInt())).thenReturn(base);
        when(userLangChainDataService.findListByBotId(anyInt())).thenReturn(Collections.singletonList(info));
        when(mockRequest.getHeader("Authorization")).thenReturn("Bearer token");
        
        when(mockHttpClient.newCall(any(Request.class))).thenAnswer(invocation -> {
            Request request = invocation.getArgument(0);
            Response response = new Response.Builder()
                .request(request)
                .protocol(Protocol.HTTP_1_1)
                .code(200)
                .message("OK")
                .body(ResponseBody.create("{\"code\": 0}", MediaType.parse("application/json")))
                .build();
            return response;
        });
        
        JSONObject result = maasUtil.deleteSynchronize(1, 1L, mockRequest);
        assertNotNull(result);
        assertEquals(0, result.getInteger("code"));
    }


    @Test
    public void testSynchronizeWorkFlowWithExistingUserLangChainInfo_6594575() {
        UserLangChainInfo userLangChainInfo = new UserLangChainInfo();
        userLangChainInfo.setMaasId(123L);
        userLangChainInfo.setFlowId("flow123");
        
        BotCreateForm botCreateForm = new BotCreateForm();
        botCreateForm.setBotId(1);
        botCreateForm.setName("test");
        botCreateForm.setAvatar("avatar");
        botCreateForm.setBotDesc("desc");
        botCreateForm.setPrologue("prologue");
        botCreateForm.setInputExample("example");
        botCreateForm.setAppBackground("background");
        botCreateForm.setBotType(0);
        
        when(mockRequest.getHeader("Authorization")).thenReturn("Bearer token");
        
        when(mockHttpClient.newCall(any(Request.class))).thenAnswer(invocation -> {
            Request request = invocation.getArgument(0);
            Response response = new Response.Builder()
                .request(request)
                .protocol(Protocol.HTTP_1_1)
                .code(200)
                .message("OK")
                .body(ResponseBody.create("{\"code\": 0}", MediaType.parse("application/json")))
                .build();
            return response;
        });
        
        JSONObject result = maasUtil.synchronizeWorkFlow(userLangChainInfo, botCreateForm, mockRequest, 1L, 3, null);
        assertNotNull(result);
        assertEquals(0, result.getInteger("code"));
    }


    @Test
    public void testGetAuthorizationHeaderWithNullRequest_3965994() {
        String result = MaasUtil.getAuthorizationHeader(null);
        assertEquals("", result);
    }


    @Test
    public void testGetFileTypeWithInvalidFileType_8095385() {
        JSONObject param = new JSONObject();
        param.put("fileType", "invalid");
        
        int result = MaasUtil.getFileType("invalid", param);
        assertEquals(BotUploadEnum.NONE.getValue(), result);
    }


    @Test
    public void testSetBotTagWithValidRedisData_4630336() {
        JSONObject botInfo = new JSONObject();
        botInfo.put("botId", 1);
        
        JSONObject data = new JSONObject();
        JSONArray nodes = new JSONArray();
        
        JSONObject node1 = new JSONObject();
        JSONObject nodeData1 = new JSONObject();
        JSONObject nodeMeta1 = new JSONObject();
        nodeMeta1.put("aliasName", "Knowledge Base");
        nodeData1.put("nodeMeta", nodeMeta1);
        node1.put("data", nodeData1);
        nodes.add(node1);
        
        JSONObject node2 = new JSONObject();
        JSONObject nodeData2 = new JSONObject();
        JSONObject nodeMeta2 = new JSONObject();
        nodeMeta2.put("aliasName", "Knowledge Base");
        nodeData2.put("nodeMeta", nodeMeta2);
        node2.put("data", nodeData2);
        nodes.add(node2);
        
        data.put("nodes", nodes);
        botInfo.put("data", data);
        
        String redisData = "[{\"name\":\"Knowledge Base\",\"tag\":{\"multiNode\":{\"tagName\":\"Knowledge Base Multi\",\"index\":1}}}]";
        
        when(redissonClient.getBucket(MaasUtil.BOT_TAG_LIST)).thenReturn(mockBucket);
        when(mockBucket.get()).thenReturn(redisData);
        when(chatBotTagService.update(any(), any())).thenReturn(true);
        
        assertDoesNotThrow(() -> maasUtil.setBotTag(botInfo));
    }


    @Test
    public void testCreateApiWithVersion_1318257() {
        String flowId = "flow123";
        String appid = "app456";
        String version = "v1.0";
        
        when(mockHttpClient.newCall(any(Request.class))).thenAnswer(invocation -> {
            Request request = invocation.getArgument(0);
            Response response = new Response.Builder()
                .request(request)
                .protocol(Protocol.HTTP_1_1)
                .code(200)
                .message("OK")
                .body(ResponseBody.create("{\"code\": 0}", MediaType.parse("application/json")))
                .build();
            return response;
        });
        
        assertDoesNotThrow(() -> maasUtil.createApi(flowId, appid, version));
    }


    @Test
    public void testCopyWorkFlowWithNullUrl_7205011() {
        Long maasId = 123L;
        Integer version = 1;
        Long targetId = 456L;
        TalkAgentConfigDto talkAgentConfig = new TalkAgentConfigDto();
        
        when(mockRequest.getHeader("Authorization")).thenReturn("Bearer token");
        
        assertThrows(BusinessException.class, () -> {
            maasUtil.copyWorkFlow(maasId, mockRequest, version, targetId, talkAgentConfig);
        });
    }


    @Test
    public void testGetInputsTypeWithFileTypes_1609173() {
        UserLangChainInfo chainInfo = new UserLangChainInfo();
        chainInfo.setFlowId("flow123");
        
        when(mockHttpClient.newCall(any(Request.class))).thenAnswer(invocation -> {
            Request request = invocation.getArgument(0);
            Response response = new Response.Builder()
                .request(request)
                .protocol(Protocol.HTTP_1_1)
                .code(200)
                .message("OK")
                .body(ResponseBody.create("{\"code\": 0, \"data\": [{\"name\": \"fileInput\", \"allowedFileType\": [\"pdf\"], \"required\": true, \"schema\": {\"type\": \"string\"}}]}", MediaType.parse("application/json")))
                .build();
            return response;
        });
        
        when(chatBotBaseMapper.selectById(anyInt())).thenReturn(new ChatBotBase());
        when(userLangChainDataService.updateByBotId(anyInt(), any())).thenReturn(true);
        
        JSONObject result = maasUtil.getInputsType(1, chainInfo, "Bearer token");
        assertNotNull(result);
        assertEquals(0, result.getInteger("code"));
    }


    @Test
    public void testKeepOldValueWithFileArray_2768569() {
        JSONObject param = new JSONObject();
        param.put("type", "array-string");
        param.put("schema", new JSONObject().fluentPut("type", "array-string"));
        
        List<JSONObject> extraInputs = Collections.singletonList(param);
        
        JSONObject result = MaasUtil.keepOldValue(extraInputs);
        assertNotNull(result);
        assertTrue(result.isEmpty());
    }


    @Test
    public void testIsFileArrayWithNullSchema_652243() {
        JSONObject param = new JSONObject();
        param.put("type", "string");
        param.put("schema", null);
        
        boolean result = MaasUtil.isFileArray(param);
        assertFalse(result);
    }


    @Test
    public void testDeleteSynchronizeWithValidParametersAndSuccess_3320586() {
        ChatBotBase base = new ChatBotBase();
        base.setVersion(3);
        
        UserLangChainInfo info = new UserLangChainInfo();
        info.setMaasId(123L);
        
        when(chatBotBaseMapper.selectById(anyInt())).thenReturn(base);
        when(userLangChainDataService.findListByBotId(anyInt())).thenReturn(Collections.singletonList(info));
        when(mockRequest.getHeader("Authorization")).thenReturn("Bearer token");
        
        when(mockHttpClient.newCall(any(Request.class))).thenAnswer(invocation -> {
            Request request = invocation.getArgument(0);
            Response response = new Response.Builder()
                .request(request)
                .protocol(Protocol.HTTP_1_1)
                .code(200)
                .message("OK")
                .body(ResponseBody.create("{\"code\": 0, \"message\": \"success\"}", MediaType.parse("application/json")))
                .build();
            return response;
        });
        
        JSONObject result = maasUtil.deleteSynchronize(1, 1L, mockRequest);
        assertNotNull(result);
        assertEquals(0, result.getInteger("code"));
        assertEquals("success", result.getString("message"));
    }


    @Test
    public void testSynchronizeWorkFlowWithNullUserLangChainInfoAndSuccess_5175212() {
        UserLangChainInfo userLangChainInfo = null;
        BotCreateForm botCreateForm = new BotCreateForm();
        botCreateForm.setBotId(1);
        botCreateForm.setName("test");
        botCreateForm.setAvatar("avatar");
        botCreateForm.setBotDesc("desc");
        botCreateForm.setPrologue("prologue");
        botCreateForm.setInputExample("example");
        botCreateForm.setAppBackground("background");
        botCreateForm.setBotType(0);
        
        when(mockRequest.getHeader("Authorization")).thenReturn("Bearer token");
        
        when(mockHttpClient.newCall(any(Request.class))).thenAnswer(invocation -> {
            Request request = invocation.getArgument(0);
            Response response = new Response.Builder()
                .request(request)
                .protocol(Protocol.HTTP_1_1)
                .code(200)
                .message("OK")
                .body(ResponseBody.create("{\"code\": 0, \"message\": \"success\"}", MediaType.parse("application/json")))
                .build();
            return response;
        });
        
        JSONObject result = maasUtil.synchronizeWorkFlow(userLangChainInfo, botCreateForm, mockRequest, 1L, 3, null);
        assertNotNull(result);
        assertEquals(0, result.getInteger("code"));
        assertEquals("success", result.getString("message"));
    }


    @Test
    public void testGetInputsTypeWithValidParametersAndSuccess_9710011() {
        UserLangChainInfo chainInfo = new UserLangChainInfo();
        chainInfo.setFlowId("flow123");
        
        when(mockHttpClient.newCall(any(Request.class))).thenAnswer(invocation -> {
            Request request = invocation.getArgument(0);
            Response response = new Response.Builder()
                .request(request)
                .protocol(Protocol.HTTP_1_1)
                .code(200)
                .message("OK")
                .body(ResponseBody.create("{\"code\": 0, \"data\": [{\"name\": \"input1\", \"schema\": {\"type\": \"string\"}, \"required\": true}]}", MediaType.parse("application/json")))
                .build();
            return response;
        });
        
        when(chatBotBaseMapper.selectById(anyInt())).thenReturn(new ChatBotBase());
        when(userLangChainDataService.updateByBotId(anyInt(), any())).thenReturn(true);
        
        JSONObject result = maasUtil.getInputsType(1, chainInfo, "Bearer token");
        assertNotNull(result);
        assertEquals(0, result.getInteger("code"));
    }


    @Test
    public void testCopyWorkFlowWithNullUrlAndException_4253119() {
        Long maasId = 123L;
        Integer version = 1;
        Long targetId = 456L;
        TalkAgentConfigDto talkAgentConfig = new TalkAgentConfigDto();
        
        when(mockRequest.getHeader("Authorization")).thenReturn("Bearer token");
        when(mockHttpClient.newCall(any(Request.class))).thenAnswer(invocation -> {
            Request request = invocation.getArgument(0);
            Response response = new Response.Builder()
                .request(request)
                .protocol(Protocol.HTTP_1_1)
                .code(200)
                .message("OK")
                .body(ResponseBody.create("{\"code\": 0}", MediaType.parse("application/json")))
                .build();
            return response;
        });
        
        assertThrows(BusinessException.class, () -> {
            maasUtil.copyWorkFlow(maasId, mockRequest, version, targetId, talkAgentConfig);
        });
    }


    @Test
    public void testGetAuthorizationHeaderWithNullRequest_7702949() {
        String result = MaasUtil.getAuthorizationHeader(null);
        assertEquals("", result);
    }


    @Test
    public void testGetFileTypeWithValidFileTypeAndArrayParameter_5601455() {
        JSONObject param = new JSONObject();
        param.put("fileType", "array");
        
        int result = MaasUtil.getFileType("image", param);
        assertEquals(BotUploadEnum.IMG_ARRAY.getValue(), result);
    }

    @Test
    void testPlaceHolder() {
        assertTrue(true);
    }
}
